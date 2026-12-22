#!/usr/bin/env python3
"""Run the review-loop skill on a GitHub pull request in a dedicated worktree."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pr_launcher import (
    PrLauncherError,
    PullRequest,
    UsageParser,
    ensure_repo,
    parse_pr,
    remove_worktree,
    run,
)

USAGE = "Usage: review-loop [--max-rounds N] [--until high|medium|low] [--model MODEL] [--review-model MODEL] [--thinking LEVEL] [--profile NAME] <github-pr-url|repo#number|owner/repo#number>"


@dataclass(frozen=True)
class Options:
    pr: str
    max_rounds: int
    until: str
    model: str | None
    review_model: str | None
    thinking: str
    profile: str | None


@dataclass(frozen=True)
class Worktree:
    path: Path
    owned: bool


def main(argv: list[str]) -> int:
    try:
        options = parse_arguments(argv)
        pr = parse_pr(options.pr)
        head = check_pr(pr)
        repo_dir = ensure_repo(pr)
        run(
            [
                "git",
                "-C",
                str(repo_dir),
                "fetch",
                "origin",
                f"+refs/heads/{head}:refs/remotes/origin/{head}",
            ]
        )

        worktree = resolve_worktree(repo_dir, pr, head)
        retain = True
        try:
            run_omp(worktree.path, pr, options)
            retain = worktree.owned and not removable(worktree.path, head)
            if worktree.owned and not retain:
                retain = not remove_worktree(repo_dir, worktree.path, force=False)
        finally:
            if worktree.owned and retain:
                print(f"Worktree retained: {worktree.path}", file=sys.stderr)
    except PrLauncherError as error:
        print(str(error), file=sys.stderr)
        return error.exit_code
    except subprocess.CalledProcessError as error:
        print(
            f"Command failed ({error.returncode}): {' '.join(error.cmd)}",
            file=sys.stderr,
        )
        return error.returncode
    except KeyboardInterrupt:
        print("Review loop interrupted.", file=sys.stderr)
        return 130

    return 0


def parse_arguments(argv: list[str]) -> Options:
    parser = UsageParser(USAGE)
    parser.add_argument("pr")
    parser.add_argument("--max-rounds", type=int, default=3)
    parser.add_argument("--until", choices=("high", "medium", "low"), default="high")
    parser.add_argument("--model", default=None)
    parser.add_argument("--review-model", default=None)
    parser.add_argument("--thinking", default="high")
    parser.add_argument("--profile", default=None)
    parsed = parser.parse_args(argv[1:])
    if parsed.max_rounds < 1:
        raise PrLauncherError(USAGE, 2)
    return Options(
        pr=parsed.pr,
        max_rounds=parsed.max_rounds,
        until=parsed.until,
        model=parsed.model,
        review_model=parsed.review_model,
        thinking=parsed.thinking,
        profile=parsed.profile,
    )


def check_pr(pr: PullRequest) -> str:
    """Refuse pull requests the loop must not touch; return the head branch."""
    view = run(
        [
            "gh",
            "pr",
            "view",
            pr.url,
            "--json",
            "headRefName,isCrossRepository,state,assignees",
        ],
        capture=True,
    )
    info = json.loads(view.stdout)
    login = run(["gh", "api", "user", "--jq", ".login"], capture=True).stdout.strip()

    if info["state"] != "OPEN":
        raise PrLauncherError("Pull request is not open.")
    logins = [assignee["login"] for assignee in info["assignees"]]
    if login.lower() not in (name.lower() for name in logins):
        raise PrLauncherError(
            f"review-loop only runs on pull requests assigned to you ({login}); "
            f"{pr.url} is assigned to {', '.join(logins) or 'no one'}. "
            "Use review-pr for a read-only review."
        )
    if info["isCrossRepository"]:
        raise PrLauncherError("review-loop cannot push to a fork pull request.")
    return info["headRefName"]


def checked_out_path(repo_dir: Path, head: str) -> Path | None:
    listing = run(
        ["git", "-C", str(repo_dir), "worktree", "list", "--porcelain"],
        capture=True,
    ).stdout
    for block in listing.split("\n\n"):
        path: str | None = None
        branch: str | None = None
        for line in block.splitlines():
            if line.startswith("worktree "):
                path = line.removeprefix("worktree ")
            elif line.startswith("branch "):
                branch = line.removeprefix("branch ")
        if path is not None and branch == f"refs/heads/{head}":
            return Path(path)
    return None


def is_clean(worktree_dir: Path) -> bool:
    status = run(
        ["git", "-C", str(worktree_dir), "status", "--porcelain"], capture=True
    )
    return not status.stdout.strip()


def fast_forward(worktree_dir: Path, head: str) -> None:
    run(["git", "-C", str(worktree_dir), "merge", "--ff-only", f"origin/{head}"])


def resolve_worktree(repo_dir: Path, pr: PullRequest, head: str) -> Worktree:
    existing = checked_out_path(repo_dir, head)
    if existing is not None:
        if not is_clean(existing):
            raise PrLauncherError(
                f"Worktree {existing} has uncommitted changes; commit or stash them first."
            )
        fast_forward(existing, head)
        if has_unpushed(existing, head):
            raise PrLauncherError(
                f"Local branch {head} in {existing} is ahead of origin/{head}; "
                "push or reset it before running review-loop."
            )
        return Worktree(existing, owned=False)

    root_env = os.environ.get("REVIEW_PR_WORKTREE_ROOT")
    root = Path(root_env).expanduser() if root_env else Path(tempfile.gettempdir())
    root.mkdir(parents=True, exist_ok=True)
    worktree_dir = Path(
        tempfile.mkdtemp(prefix=f"review-loop-{pr.repo}-{pr.number}-", dir=root)
    )
    worktree_dir.rmdir()
    # Skip git-crypt decryption; linked worktrees fail to resolve the shared commondir key.
    add = ["git", "-C", str(repo_dir), "-c", "filter.git-crypt.smudge=cat", "worktree", "add"]
    local = run(
        [
            "git",
            "-C",
            str(repo_dir),
            "rev-parse",
            "--verify",
            "--quiet",
            f"refs/heads/{head}",
        ],
        capture=True,
        check=False,
    )
    if local.returncode == 0:
        run([*add, str(worktree_dir), head])
        try:
            fast_forward(worktree_dir, head)
        except subprocess.CalledProcessError:
            remove_worktree(repo_dir, worktree_dir)
            raise PrLauncherError(
                f"Local branch {head} has diverged from origin/{head}; "
                "reconcile it before running review-loop."
            ) from None
        if has_unpushed(worktree_dir, head):
            remove_worktree(repo_dir, worktree_dir)
            raise PrLauncherError(
                f"Local branch {head} is ahead of origin/{head}; "
                "push or reset it before running review-loop."
            )
    else:
        run([*add, "--track", "-b", head, str(worktree_dir), f"origin/{head}"])
    return Worktree(worktree_dir, owned=True)


def has_unpushed(worktree_dir: Path, head: str) -> bool:
    unpushed = run(
        ["git", "-C", str(worktree_dir), "rev-list", "--count", f"origin/{head}..HEAD"],
        capture=True,
    )
    return unpushed.stdout.strip() != "0"


def removable(worktree_dir: Path, head: str) -> bool:
    """True when the worktree is clean and has nothing unpushed."""
    return is_clean(worktree_dir) and not has_unpushed(worktree_dir, head)


def run_omp(worktree_dir: Path, pr: PullRequest, options: Options) -> None:
    command = ["omp", "--cwd", str(worktree_dir)]
    if options.model is not None:
        command += ["--model", options.model]
    if options.review_model is not None:
        command += ["--slow", options.review_model]
    command += ["--thinking", options.thinking]
    if options.profile is not None:
        command += ["--profile", options.profile]
    command += [
        "--no-prewalk",
        f"/skill:review-loop {pr.url} --max-rounds {options.max_rounds} --until {options.until}",
    ]
    run(command)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
