#!/usr/bin/env python3
"""home_spec: generates the `mise dot` deploy spec for the dotfiles repo.

mise's `symlink-each` mode into `~` must walk the whole home directory (including
mounts such as ~/OrbStack) to find stale links, which does not finish on this
machine. So every deployed file gets its own explicit `symlink` entry, which
mise applies without scanning anything. The spec is generated from `git ls-files`
and committed at .config/mise/conf.d/dotfiles.toml (deployed to
~/.config/mise/conf.d/dotfiles.toml like any other tracked file).

Classes of tracked path:
  linked        every path not listed below: ~/<p> -> ~/dev/dotfiles/<p>
  repo-only     tooling that never appears in $HOME (REPO_ONLY)
  launchd       plists that install-launchagents/-daemons copy (launchd ignores links)
  copy-class    app-owned files whose committed blob is scrubbed by a clean filter;
                seeded once as copies, captured back with `just home-capture`
  out-of-repo   tracked symlinks whose relative target leaves the repo; deployed as
                direct links to their real sources
  dangling      tracked symlinks to absolute paths that may not exist (mise only
                links to existing sources); `links` recreates them with the repo's
                own link text

Usage:
  home_spec.py generate [--repo DIR] [--source DIR]   rewrite the spec
  home_spec.py check [--repo DIR] [--source DIR]      exit 1 when the spec is stale
  home_spec.py links [--repo DIR]      recreate the dangling-class links in $HOME,
                                       migrate pre-migration symlink-only skill directories,
                                       and unlink legacy directory symlinks under file-linked
                                       skill roots before `mise dot apply`

Copyright: Ben Chatelain. MIT.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

# Where the primary checkout lives on every machine that deploys this spec. The
# committed spec must be byte-identical everywhere, so this is a convention, not
# something derived per machine (home-capture, home-apply-hook, and home.just
# derive the live checkout from `git rev-parse --git-common-dir` instead). A
# clone elsewhere needs `just home-spec <dir>` (which passes `--source <dir>`)
# and an uncommitted spec.
REPO_HOME = "~/dev/dotfiles"
SPEC = ".config/mise/conf.d/dotfiles.toml"
ICON = "Icon\r"

# Anchored repo-relative paths (a directory excludes everything beneath it).
REPO_ONLY = (
    ".adr-dir",
    ".claude/commands-archive",
    ".gitattributes",
    ".github",
    ".gitignore",
    ".omp/config.yml",
    "LICENSE.md",
    "PLAN.md",
    "README.md",
    "TODO.md",
    "build.gradle.kts",
    "docs",
    "gradle",
    "gradle.properties",
    "gradlew",
    "hk.pkl",
    "justfile",
    "pyproject.toml",
    "renovate.json",
    "tests",
)
LAUNCHD = ("Library/LaunchAgents", "Library/LaunchDaemons")
COPY_CLASS = (
    ".claude.json",
    ".gemini/antigravity-cli/settings.json",
    ".gemini/config/config.json",
    ".oc/config.json",
    ".omp/plugins/omp-plugins.lock.json",
    "Library/Application Support/Claude/claude_desktop_config.json",
)
OUT_OF_REPO: dict[str, str] = {}
DANGLING = (
    ".config/iterm2/AppSupport",
)
# Parent directories whose immediate tracked subdirectories are deployed as a
# single directory symlink (~/<parent>/<child> -> ~/dev/dotfiles/<parent>/<child>)
# instead of one symlink per file. Codex skips file-level SKILL.md symlinks
# outside the dotfiles checkout, whereas directory-level symlinks (matching
# OUT_OF_REPO skills) are discovered everywhere.
DIR_LINK_PARENTS = (
    ".agents/skills",
)
# Parent directories whose immediate tracked subdirectories hold file-level
# symlinks (~/<parent>/<child>/SKILL.md -> ~/dev/dotfiles/<parent>/<child>/SKILL.md).
# If ~/<parent>/<child> is itself a legacy directory symlink (e.g. pointing into
# an external skill repo), `mise dot apply` traverses through it and overwrites
# upstream files, so `links` unlinks the directory symlink first.
FILE_LINK_PARENTS = (
    ".claude/skills",
)

_ANCHORED = REPO_ONLY + LAUNCHD + COPY_CLASS + DANGLING + tuple(OUT_OF_REPO)


def tracked(repo: Path) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z", "--cached"],
        capture_output=True,
        check=True,
    ).stdout.decode()
    return [p for p in out.split("\0") if p]


def excluded(path: str) -> bool:
    """True when `path` is not deployed as a plain link (any other class)."""
    if ICON in path.split("/"):
        return True
    return any(path == x or path.startswith(x + "/") for x in _ANCHORED)


def _dir_link_target(path: str) -> str | None:
    """Return `<parent>/<child>` when `path` is a file inside a DIR_LINK_PARENTS subdir."""
    for parent in DIR_LINK_PARENTS:
        prefix = parent + "/"
        if path.startswith(prefix):
            rest = path[len(prefix) :]
            if "/" in rest:
                child = rest.split("/", 1)[0]
                return f"{parent}/{child}"
    return None


def dir_link_paths(repo: Path) -> list[str]:
    dirs: set[str] = set()
    for p in tracked(repo):
        if excluded(p):
            continue
        collapsed = _dir_link_target(p)
        if collapsed is not None:
            dirs.add(collapsed)
    return sorted(dirs)


def _file_link_dir(path: str) -> str | None:
    """Return `<parent>/<child>` when `path` is a file inside a FILE_LINK_PARENTS subdir."""
    for parent in FILE_LINK_PARENTS:
        prefix = parent + "/"
        if path.startswith(prefix):
            rest = path[len(prefix) :]
            if "/" in rest:
                child = rest.split("/", 1)[0]
                return f"{parent}/{child}"
    return None


def file_link_dirs(repo: Path) -> list[str]:
    dirs: set[str] = set()
    for p in tracked(repo):
        if excluded(p):
            continue
        parent_dir = _file_link_dir(p)
        if parent_dir is not None:
            dirs.add(parent_dir)
    return sorted(dirs)


def _home_link_source(path: str) -> str | None:
    """Return a $HOME-local symlink target when a tracked relative link should
    resolve inside $HOME rather than inside the dotfiles checkout.

    OMP named profiles link `extensions -> ../../../agent/extensions`. Linking
    through the checkout omits untracked $HOME extensions such as
    `~/.omp/agent/extensions/cmux-omp-session.ts`; pointing directly at
    `~/.omp/agent/extensions` (relative = true) lets profiles see both tracked
    and machine-installed extensions.
    """
    parts = path.split("/")
    if (
        len(parts) == 5
        and parts[0] == ".omp"
        and parts[1] == "profiles"
        and parts[3] == "agent"
        and parts[4] == "extensions"
    ):
        return "~/.omp/agent/extensions"
    return None


def home_link_map(repo: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for p in tracked(repo):
        if excluded(p):
            continue
        target = _home_link_source(p)
        if target is not None:
            mapping[p] = target
    return dict(sorted(mapping.items()))


def link_paths(repo: Path) -> list[str]:
    paths: set[str] = set()
    for p in tracked(repo):
        if excluded(p) or _home_link_source(p) is not None:
            continue
        collapsed = _dir_link_target(p)
        paths.add(collapsed if collapsed is not None else p)
    return sorted(paths)


def _q(text: str) -> str:
    # JSON string escapes are a subset of TOML basic-string escapes.
    return json.dumps(text, ensure_ascii=False)


def render(repo: Path, source_root: str = REPO_HOME) -> str:
    lines = [
        "# Generated by scripts/home_spec.py from `git ls-files`; do not edit.",
        "# Regenerate with `just home-spec` (also run by `just generate`).",
        "#",
        f"# Deploys the dotfiles repo (primary checkout {source_root}) into $HOME: one",
        "# explicit `symlink` entry per file, because `symlink-each` into ~ walks the",
        "# whole home directory. Loaded as global mise config through its own deployed",
        "# link ~/.config/mise/conf.d/dotfiles.toml. Sources are absolute so `mise dot",
        "# apply` run from a linked worktree still deploys the primary checkout.",
        "#",
        "# Copyright: Ben Chatelain. MIT.",
        "",
    ]
    for path in link_paths(repo):
        lines += [
            f"[dotfiles.{_q('~/' + path)}]",
            f"source = {_q(source_root + '/' + path)}",
            'mode = "symlink"',
            "relative = false",
            "",
        ]
    for path in COPY_CLASS:
        lines += [
            f"[dotfiles.{_q('~/' + path)}]",
            f"source = {_q(source_root + '/' + path)}",
            'mode = "copy"',
            "create_if_missing = true",
            'permissions = "0600"',
            "",
        ]
    for path, source in {**OUT_OF_REPO, **home_link_map(repo)}.items():
        lines += [
            f"[dotfiles.{_q('~/' + path)}]",
            f"source = {_q(source)}",
            'mode = "symlink"',
            "relative = true",
            "",
        ]
    return "\n".join(lines)


def unclassified_symlinks(repo: Path) -> dict[str, str]:
    """Tracked relative symlinks deployed as plain links that mise cannot apply.

    mise refuses a source that does not exist, and one such entry aborts the
    whole apply, so a plain link must resolve to a path that exists. A tracked
    relative link is therefore unclassified when its repo-relative resolution
    is missing (e.g. `../../dev/agents/skills/skills/<new>`, which resolves
    inside the repo root but to nothing) or when it leaves the repo entirely
    (`~/p -> repo/p -> ../elsewhere` resolves against the repo's directory, so
    the hand-listed OUT_OF_REPO or DANGLING classes must claim it). Absolute
    targets resolve identically from anywhere and need no class, so they are
    left alone (e.g. bin/plistbuddy -> /usr/libexec/PlistBuddy).
    """
    root = repo.resolve()
    stray: dict[str, str] = {}
    for path in sorted(p for p in tracked(repo) if not excluded(p)):
        full = repo / path
        if not full.is_symlink():
            continue
        text = os.readlink(full)
        if os.path.isabs(text):
            continue
        resolved = full.resolve()
        if not resolved.exists():
            stray[path] = f"its target {text!r} does not exist"
        elif not resolved.is_relative_to(root):
            stray[path] = f"its target {text!r} leaves the repo"
    return stray


def _contains_only_repo_symlinks(directory: Path, repo: Path) -> bool:
    """True when every non-directory entry beneath `directory` is a symlink into `repo`."""
    root = repo.resolve()
    for dirpath, dirnames, filenames in os.walk(directory):
        base = Path(dirpath)
        for name in filenames:
            link = base / name
            if not link.is_symlink() or not link.resolve().is_relative_to(root):
                return False
        # Do not descend into symlinked subdirectories; they are already links.
        dirnames[:] = [d for d in dirnames if not (base / d).is_symlink()]
    return True


def ensure_links(repo: Path) -> int:
    """Recreate dangling links and migrate pre-migration skill dirs/symlinks."""
    home = Path(os.environ["HOME"])
    for parent in FILE_LINK_PARENTS:
        parent_path = home / parent
        if parent_path.is_symlink():
            parent_path.unlink()
            print(f"migrated ~/{parent} (unlinked parent directory symlink before file-level apply)")
    for path in file_link_dirs(repo):
        target = home / path
        if target.is_symlink():
            target.unlink()
            print(f"migrated ~/{path} (unlinked directory symlink before file-level apply)")
    for path in dir_link_paths(repo):
        target = home / path
        if target.is_symlink() or not target.is_dir():
            continue
        if _contains_only_repo_symlinks(target, repo):
            shutil.rmtree(target)
            print(f"migrated ~/{path} (removed pre-migration symlink directory)")
        else:
            print(
                f"home_spec: {target} contains files that are not links into the repo; left alone (cannot replace with directory link)",
                file=sys.stderr,
            )
    for path in DANGLING:
        src = repo / path
        if not src.is_symlink():
            continue
        text = os.readlink(src)
        target = home / path
        if target.is_symlink() and os.readlink(target) == text:
            continue
        if os.path.lexists(target):
            print(f"home_spec: {target} exists and is not the expected link; left alone", file=sys.stderr)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(text)
        print(f"linked ~/{path} -> {text}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate the mise dot deploy spec.")
    ap.add_argument("action", choices=("generate", "check", "links"))
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--source", default=REPO_HOME, help="primary checkout path written into each source")
    args = ap.parse_args()
    repo = Path(args.repo)
    if args.action == "links":
        return ensure_links(repo)
    spec = repo / SPEC
    if args.action == "check":
        stray = unclassified_symlinks(repo)
        for path, reason in stray.items():
            print(
                f"unclassified: tracked symlink {path} {reason}; add it to OUT_OF_REPO or DANGLING in scripts/home_spec.py",
                file=sys.stderr,
            )
        if stray:
            return 1
    want = render(repo, args.source)
    if args.action == "generate":
        spec.parent.mkdir(parents=True, exist_ok=True)
        if not spec.exists() or spec.read_text() != want:
            spec.write_text(want)
            print(f"wrote {SPEC}")
        return 0
    if not spec.exists() or spec.read_text() != want:
        print(f"stale: {SPEC} differs from git ls-files; run: just home-spec", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
