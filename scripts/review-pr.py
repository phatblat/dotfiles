#!/usr/bin/env python3
"""Review a GitHub pull request with OMP and preserve interactive follow-up."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

USAGE = "Usage: review-pr [--model MODEL] [--thinking LEVEL] [--profile NAME] <github-pr-url|repo#number|owner/repo#number>"
GETDITTO_OWNER = "getditto"
DEFAULT_THREAD_WINDOW = 5
DAILY_NOTES_DIR = Path.home() / "2ndBrain" / "daily-notes"
GETDITTO_CLONE_ROOT = "~/dev/_GETDITTO"
DEFAULT_CLONE_ROOT = "~/dev/_GITHUB"
DEFAULT_SEARCH_ROOTS = "~/dev"
MAX_SEARCH_DEPTH = 3


@dataclass(frozen=True)
class PullRequest:
    owner: str
    repo: str
    number: int

    @property
    def url(self) -> str:
        return f"https://github.com/{self.owner}/{self.repo}/pull/{self.number}"


@dataclass(frozen=True)
class ReviewThread:
    path: str
    lines: tuple[int, ...]


def main(argv: list[str]) -> int:
    try:
        pr_value, model, thinking, profile = parse_arguments(argv)
        pr = parse_pr(pr_value)
        repo_dir = ensure_repo(pr)
        ref = f"refs/remotes/origin/pr/{pr.number}"
        base_ref, threads = fetch_pr_context(pr)
        run(
            [
                "git",
                "-C",
                str(repo_dir),
                "fetch",
                "origin",
                f"+pull/{pr.number}/head:{ref}",
                f"+{base_ref}:refs/remotes/origin/{base_ref}",
            ]
        )

        worktree_dir = create_worktree(repo_dir, pr, ref)
        preserve_worktree = True
        try:
            initial_head = worktree_head(worktree_dir)
            run_omp_review(
                worktree_dir,
                pr,
                base_ref,
                threads,
                model=model,
                thinking=thinking,
                profile=profile,
            )
            preserve_worktree = worktree_changed(worktree_dir, initial_head)
        finally:
            if not preserve_worktree:
                preserve_worktree = not remove_worktree(
                    repo_dir, worktree_dir, force=False
                )
            if preserve_worktree:
                print(f"Worktree retained: {worktree_dir}", file=sys.stderr)
    except ReviewPrError as error:
        print(str(error), file=sys.stderr)
        return error.exit_code
    except subprocess.CalledProcessError as error:
        print(
            f"Command failed ({error.returncode}): {' '.join(error.cmd)}",
            file=sys.stderr,
        )
        return error.returncode
    except KeyboardInterrupt:
        print("Review interrupted.", file=sys.stderr)
        return 130

    return 0


class ReviewPrError(Exception):
    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


class UsageParser(argparse.ArgumentParser):
    def format_usage(
        self, formatter: argparse.HelpFormatter | None = None
    ) -> str:
        del formatter  # fixed usage text, never rendered through the formatter
        return f"{USAGE}\n"

    def error(self, message: str) -> NoReturn:
        raise ReviewPrError(USAGE, 2)


def parse_arguments(argv: list[str]) -> tuple[str, str | None, str, str | None]:
    parser = UsageParser(add_help=False, allow_abbrev=False)
    parser.add_argument("pr")
    parser.add_argument("--model", default=None)
    parser.add_argument("--thinking", default="high")
    parser.add_argument("--profile", default=None)
    parsed = parser.parse_args(argv[1:])
    return parsed.pr, parsed.model, parsed.thinking, parsed.profile


def parse_pr(value: str) -> PullRequest:
    url_match = re.fullmatch(
        r"https://github\.com/([^/]+)/([^/]+)/(?:pull|stack)/([0-9]+)(?:[/?#].*)?",
        value,
    )
    if url_match:
        owner, repo, number = url_match.groups()
        return PullRequest(owner.lower(), repo, int(number))

    short_match = re.fullmatch(
        r"(?:([A-Za-z0-9_.-]+)/)?([A-Za-z0-9_.-]+)#([0-9]+)", value
    )
    if short_match:
        owner, repo, number = short_match.groups()
        return PullRequest((owner or default_owner()).lower(), repo, int(number))

    raise ReviewPrError(
        "Expected https://github.com/<owner>/<repo>/pull/<number> (or /stack/<number>), "
        "<owner>/<repo>#<number>, or <repo>#<number>.",
        2,
    )


def default_owner() -> str:
    return os.environ.get("REVIEW_PR_DEFAULT_OWNER", GETDITTO_OWNER).lower()


def ensure_repo(pr: PullRequest) -> Path:
    existing = find_existing_clone(pr)
    if existing is not None:
        return existing

    repo_dir = fallback_repo_dir(pr)
    if repo_dir.exists():
        return repo_dir

    repo_dir.parent.mkdir(parents=True, exist_ok=True)
    run(["gh", "repo", "clone", f"{pr.owner}/{pr.repo}", str(repo_dir)])
    return repo_dir


def fallback_repo_dir(pr: PullRequest) -> Path:
    if pr.owner == GETDITTO_OWNER:
        root = Path(
            os.environ.get("REVIEW_PR_GETDITTO_ROOT", GETDITTO_CLONE_ROOT)
        ).expanduser()
        return root / pr.repo
    root = Path(os.environ.get("REVIEW_PR_CLONE_ROOT", DEFAULT_CLONE_ROOT)).expanduser()
    return root / pr.owner / pr.repo


def find_existing_clone(pr: PullRequest) -> Path | None:
    slug = f"{pr.owner}/{pr.repo}".lower()
    matches = [
        candidate
        for root in search_roots()
        for candidate in iter_clones(root, MAX_SEARCH_DEPTH)
        if candidate.name.lower() == pr.repo.lower() and origin_slug(candidate) == slug
    ]
    if not matches:
        return None
    matches.sort(key=lambda path: (len(path.parts), str(path)))
    if len(matches) > 1:
        print(
            f"Multiple clones match {pr.owner}/{pr.repo}; using {matches[0]}.",
            file=sys.stderr,
        )
    return matches[0]


def search_roots() -> list[Path]:
    value = os.environ.get("REVIEW_PR_SEARCH_ROOTS", DEFAULT_SEARCH_ROOTS)
    return [Path(entry).expanduser() for entry in value.split(":") if entry]


def iter_clones(root: Path, depth: int) -> Iterator[Path]:
    if depth < 1:
        return
    try:
        with os.scandir(root) as scan:
            entries = sorted(scan, key=lambda entry: entry.name)
    except OSError:
        return
    for entry in entries:
        if entry.name.startswith(".") or not entry.is_dir(follow_symlinks=False):
            continue
        path = Path(entry.path)
        if (path / ".git").exists():
            yield path
            continue
        yield from iter_clones(path, depth - 1)


def origin_slug(repo_dir: Path) -> str | None:
    result = run(
        ["git", "-C", str(repo_dir), "remote", "get-url", "origin"],
        capture=True,
        check=False,
    )
    if result.returncode != 0:
        return None
    match = re.fullmatch(
        r"(?:(?:https?|ssh|git)://)?(?:[^@/]+@)?github\.com[:/]+([^/]+)/(.+?)(?:\.git)?/?",
        result.stdout.strip(),
    )
    if not match:
        return None
    owner, repo = match.groups()
    return f"{owner.lower()}/{repo.lower()}"


def create_worktree(repo_dir: Path, pr: PullRequest, ref: str) -> Path:
    root_env = os.environ.get("REVIEW_PR_WORKTREE_ROOT")
    root = Path(root_env).expanduser() if root_env else Path(tempfile.gettempdir())
    root.mkdir(parents=True, exist_ok=True)
    worktree_dir = Path(
        tempfile.mkdtemp(prefix=f"review-pr-{pr.repo}-{pr.number}-", dir=root)
    )
    worktree_dir.rmdir()
    run(
        [
            "git",
            "-C",
            str(repo_dir),
            # Skip git-crypt decryption; linked worktrees fail to resolve the shared commondir key.
            "-c",
            "filter.git-crypt.smudge=cat",
            "worktree",
            "add",
            "--detach",
            str(worktree_dir),
            ref,
        ]
    )
    return worktree_dir


def remove_worktree(repo_dir: Path, worktree_dir: Path, *, force: bool = True) -> bool:
    command = [
        "git",
        "-C",
        str(repo_dir),
        "worktree",
        "remove",
    ]
    if force:
        command.append("--force")
    command.append(str(worktree_dir))

    try:
        run(command)
        return True
    except subprocess.CalledProcessError:
        if not force:
            return False
        shutil.rmtree(worktree_dir, ignore_errors=True)
        return True


def fetch_pr_context(
    pr: PullRequest,
) -> tuple[str, list[ReviewThread]]:
    query = """
query($owner: String!, $name: String!, $number: Int!, $after: String) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      baseRefName
      reviewThreads(first: 100, after: $after) {
        pageInfo { hasNextPage endCursor }
        nodes {
          isResolved
          path
          line
          originalLine
          startLine
          originalStartLine
        }
      }
    }
  }
}
"""
    threads: list[ReviewThread] = []
    cursor: str | None = None
    base_ref: str | None = None

    while True:
        command = [
            "gh",
            "api",
            "graphql",
            "-f",
            f"query={query}",
            "-F",
            f"owner={pr.owner}",
            "-F",
            f"name={pr.repo}",
            "-F",
            f"number={pr.number}",
        ]
        if cursor:
            command.extend(["-F", f"after={cursor}"])

        result = run(command, capture=True)
        payload = json.loads(result.stdout)
        pull_request = payload["data"]["repository"]["pullRequest"]
        base_ref = base_ref or pull_request["baseRefName"]
        review_threads = pull_request["reviewThreads"]

        for node in review_threads["nodes"]:
            if node["isResolved"]:
                continue
            lines = tuple(
                sorted(
                    {
                        int(value)
                        for key in (
                            "line",
                            "originalLine",
                            "startLine",
                            "originalStartLine",
                        )
                        if (value := node.get(key)) is not None
                    }
                )
            )
            if lines:
                threads.append(ReviewThread(node["path"], lines))

        page_info = review_threads["pageInfo"]
        if not page_info["hasNextPage"]:
            if not isinstance(base_ref, str) or not base_ref:
                raise ReviewPrError("GitHub PR did not provide a base branch.")
            return base_ref, threads
        cursor = page_info["endCursor"]


def run_omp_review(
    worktree_dir: Path,
    pr: PullRequest,
    base_ref: str,
    threads: list[ReviewThread],
    *,
    model: str | None,
    thinking: str,
    profile: str | None,
) -> None:
    thread_payload = [
        {"path": thread.path, "lines": list(thread.lines)} for thread in threads
    ]
    prompt = (
        f"/skill:review-pr Review {pr.url} against origin/{base_ref}. "
        "run inline: already in a fresh review session. "
        "review-only: do not edit files, commit, push, or post GitHub comments. "
        "Suppress findings overlapping the supplied unresolved threads within "
        f"±{thread_window()} lines. Existing unresolved threads: "
        f"{json.dumps(thread_payload, separators=(',', ':'))}. "
        "Present the report, then remain interactive for follow-up."
    )
    command = [
        "omp",
        "--cwd",
        str(worktree_dir),
        "--add-dir",
        str(DAILY_NOTES_DIR),
    ]
    if model is not None:
        command += ["--model", model]
    command += ["--thinking", thinking]
    if profile is not None:
        command += ["--profile", profile]
    command += ["--no-prewalk", prompt]
    run(command)


def worktree_head(worktree_dir: Path) -> str:
    result = run(["git", "-C", str(worktree_dir), "rev-parse", "HEAD"], capture=True)
    return result.stdout.strip()


def worktree_changed(worktree_dir: Path, initial_head: str) -> bool:
    status = run(
        [
            "git",
            "-C",
            str(worktree_dir),
            "status",
            "--porcelain",
            "--ignored=matching",
        ],
        capture=True,
    )
    return bool(status.stdout.strip()) or worktree_head(worktree_dir) != initial_head


def thread_window() -> int:
    value = os.environ.get("REVIEW_PR_THREAD_WINDOW")
    if value is None:
        return DEFAULT_THREAD_WINDOW
    try:
        return int(value)
    except ValueError as error:
        raise ReviewPrError("REVIEW_PR_THREAD_WINDOW must be an integer.") from error


def run(
    command: list[str],
    *,
    capture: bool = False,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        check=check,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
