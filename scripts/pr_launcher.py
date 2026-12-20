"""Shared pull request lookup and worktree helpers for the review launchers."""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import NoReturn

GETDITTO_OWNER = "getditto"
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


class PrLauncherError(Exception):
    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


class UsageParser(argparse.ArgumentParser):
    def __init__(self, usage_text: str) -> None:
        super().__init__(add_help=False, allow_abbrev=False)
        self.usage_text = usage_text

    def format_usage(
        self, formatter: argparse.HelpFormatter | None = None
    ) -> str:
        del formatter  # fixed usage text, never rendered through the formatter
        return f"{self.usage_text}\n"

    def error(self, message: str) -> NoReturn:
        raise PrLauncherError(self.usage_text, 2)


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

    raise PrLauncherError(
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
