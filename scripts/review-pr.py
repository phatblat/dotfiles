#!/usr/bin/env python3
"""Review a GitHub pull request with OMP and preserve interactive follow-up."""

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

USAGE = "Usage: review-pr [--model MODEL] [--thinking LEVEL] [--profile NAME] <github-pr-url|repo#number|owner/repo#number>"
DEFAULT_THREAD_WINDOW = 5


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
        print("Review interrupted.", file=sys.stderr)
        return 130

    return 0


def parse_arguments(argv: list[str]) -> tuple[str, str | None, str, str | None]:
    parser = UsageParser(USAGE)
    parser.add_argument("pr")
    parser.add_argument("--model", default=None)
    parser.add_argument("--thinking", default="high")
    parser.add_argument("--profile", default=None)
    parsed = parser.parse_args(argv[1:])
    return parsed.pr, parsed.model, parsed.thinking, parsed.profile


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
                raise PrLauncherError("GitHub PR did not provide a base branch.")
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
        raise PrLauncherError("REVIEW_PR_THREAD_WINDOW must be an integer.") from error


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
