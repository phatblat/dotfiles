#!/usr/bin/env python3
"""List, validate, select, and file open backlog items.

``just backlog`` (alias ``just bl``; recipes in .config/just/backlog.just) passes
the repository root explicitly with ``--root``.

Supports the extended Backlog header schema: required ``Priority:`` and optional
``Size:``, ``After:``, and ``Decision:`` lines between the item's H1 title and
its first ``## `` heading.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from dataclasses import dataclass, replace
from pathlib import Path

PRIORITIES = ("Urgent", "High", "Medium", "Low", "Unprioritized")
INVALID_PRIORITY = "Invalid priority"
PRIORITY_RE = re.compile(r"^Priority: (" + "|".join(PRIORITIES) + r")$", re.MULTILINE)
SIZE_POINTS = {"S": 1, "M": 2, "L": 6}
HEADER_RE = re.compile(r"(Priority|Size|After|Decision): (.*)")
DECISION_LINK_RE = re.compile(r"\[(?P<id>[a-z0-9-]+)\]\(\.\./decisions/(?P=id)\.md\)")
DECISION_STATUSES = {
    "This is a proposal that is **accepted**.": "accepted",
    "This is a proposal that is **awaiting review**.": "proposed",
    "This is a **draft**; it is not ready for review.": "draft",
    "This proposal was **rejected**.": "rejected",
}
CYCLE = "After: is part of a cycle"
UNRECOGNISED = "unrecognised header line: "
READY = "ready"


@dataclass(frozen=True)
class BacklogItem:
    slug: str
    title: str
    priority_lines: tuple[str, ...]
    sized: bool = False
    size: str | None = None
    after: tuple[str, ...] = ()
    decision: str | None = None
    decision_status: str | None = None
    problems: tuple[str, ...] = ()

    @property
    def priority(self) -> str:
        """The item's priority, or ``INVALID_PRIORITY`` unless exactly one line is valid."""
        if len(self.priority_lines) == 1:
            return self.priority_lines[0]
        return INVALID_PRIORITY

    @property
    def points(self) -> int | None:
        """The item's size in points, or ``None`` when it has no valid size."""
        return SIZE_POINTS.get(self.size) if self.size else None

    @property
    def state(self) -> str | None:
        """Why an item is ready, blocked, or invalid; ``None`` for a valid unsized item."""
        if self.problems:
            return f"invalid: {self.problems[0]}"
        if not self.sized:
            return None
        if self.after:
            return f"waits on {len(self.after)}"
        if self.decision is None:
            return "needs decision"
        if self.decision == "none" or self.decision_status == "accepted":
            return READY
        return f"decision {self.decision_status}"


def _rank(priority: str) -> int:
    return PRIORITIES.index(priority) if priority in PRIORITIES else len(PRIORITIES)


def _parse_after(
    value: str, slug: str, slugs: frozenset[str]
) -> tuple[tuple[str, ...], list[str]]:
    """The slugs an ``After:`` value names, and what is wrong with them."""
    names = [name.strip() for name in value.split(",")]
    after = tuple(name for name in names if name)
    problems = ["After: has an empty entry"] if "" in names else []
    for name in dict.fromkeys(after):
        if after.count(name) > 1:
            problems.append(f"After: repeats {name!r}")
        if name == slug:
            problems.append("After: names the item itself")
        elif name not in slugs:
            problems.append(f"After: {name!r} is not an item in docs/backlog/")
    return after, problems


def _decision_status(text: str) -> str | None:
    """The state the first non-empty line under ``## Status`` names, if canonical."""
    lines = iter(text.splitlines())
    for line in lines:
        if line.strip() == "## Status":
            body = next((below for below in lines if below.strip()), "")
            return DECISION_STATUSES.get(body.strip())
    return None


def _parse_decision(
    value: str, decisions_dir: Path
) -> tuple[str | None, str | None, list[str]]:
    """A ``Decision:`` value as ``"none"`` or a decision id, its status and problems."""
    if value == "none":
        return "none", None, []
    match = DECISION_LINK_RE.fullmatch(value)
    if match is None:
        return (
            None,
            None,
            [
                f"Decision: {value!r} is neither 'none' nor a [<id>](../decisions/<id>.md) link"
            ],
        )
    decision = match["id"]
    path = decisions_dir / f"{decision}.md"
    if not path.is_file():
        return decision, None, [f"Decision: docs/decisions/{path.name} does not exist"]
    status = _decision_status(path.read_text(encoding="utf-8"))
    if status is None:
        return (
            decision,
            None,
            [f"Decision: docs/decisions/{path.name} has no recognised status"],
        )
    return decision, status, []


def _read_header(text: str) -> tuple[dict[str, list[str]], list[str]]:
    """The values of each header key between H1 and the first ``## `` heading, and problems.

    Indented lines directly under an ``After:`` line continue its value. Any
    non-blank header line of no known shape is a problem so mistyped keys fail
    loudly rather than being treated as absent.
    """
    lines = text.splitlines()
    end = next(
        (index for index, line in enumerate(lines) if line.startswith("## ")),
        len(lines),
    )
    start = next(
        (index + 1 for index, line in enumerate(lines[:end]) if line.startswith("# ")),
        0,
    )
    values: dict[str, list[str]] = {
        "Priority": [],
        "Size": [],
        "After": [],
        "Decision": [],
    }
    problems: list[str] = []
    in_after = False
    for line in lines[start:end]:
        match = HEADER_RE.fullmatch(line)
        if match:
            values[match[1]].append(match[2].strip())
            in_after = match[1] == "After"
        elif in_after and line[:1].isspace() and line.strip():
            values["After"][-1] += f" {line.strip()}"
        else:
            in_after = False
            if line.strip():
                problems.append(f"{UNRECOGNISED}{line!r}")
    return values, problems


def _read_item(path: Path, slugs: frozenset[str], decisions_dir: Path) -> BacklogItem:
    """Read and validate one backlog item at ``path``."""
    text = path.read_text(encoding="utf-8")
    title = next(
        (line[2:].strip() for line in text.splitlines() if line.startswith("# ")),
        path.stem,
    )
    values, problems = _read_header(text)
    raw_priorities = values["Priority"]
    valid_priorities = tuple(p for p in raw_priorities if p in PRIORITIES)
    for invalid in (p for p in raw_priorities if p not in PRIORITIES):
        problems.append(f"Priority: {invalid!r} is not one of {', '.join(PRIORITIES)}")
    if len(raw_priorities) == 0:
        problems.append("missing Priority: line")
    elif len(raw_priorities) > 1:
        problems.append("more than one Priority: line")
    problems += [
        f"more than one {name}: line"
        for name in ("Size", "After", "Decision")
        if len(values[name]) > 1
    ]
    size = None
    after: tuple[str, ...] = ()
    decision = decision_status = None
    if len(values["Size"]) == 1:
        if values["Size"][0] in SIZE_POINTS:
            size = values["Size"][0]
        else:
            problems.append(f"Size: {values['Size'][0]!r} is not S, M or L")
    if len(values["After"]) == 1:
        after, found = _parse_after(values["After"][0], path.stem, slugs)
        problems += found
    if len(values["Decision"]) == 1:
        decision, decision_status, found = _parse_decision(
            values["Decision"][0], decisions_dir
        )
        problems += found
    if not values["Size"]:
        problems += [
            f"{name}: needs a Size: line"
            for name in ("After", "Decision")
            if values[name]
        ]
    return BacklogItem(
        slug=path.stem,
        title=title,
        priority_lines=valid_priorities
        if len(raw_priorities) == len(valid_priorities)
        else (),
        sized=bool(values["Size"]),
        size=size,
        after=after,
        decision=decision,
        decision_status=decision_status,
        problems=tuple(problems),
    )


def _cyclic(items: list[BacklogItem]) -> set[str]:
    """The slugs of the items that reach themselves through ``After:`` lines."""
    edges = {item.slug: item.after for item in items}
    cyclic: set[str] = set()
    for slug, after in edges.items():
        seen: set[str] = set()
        todo = [name for name in after if name != slug]
        while todo:
            name = todo.pop()
            if name == slug:
                cyclic.add(slug)
                break
            if name not in seen:
                seen.add(name)
                todo.extend(edges.get(name, ()))
    return cyclic


def read_backlog(root: Path) -> list[BacklogItem]:
    """Every ``docs/backlog/*.md`` item under ``root``, by priority, then slug."""
    paths = list((root / "docs" / "backlog").glob("*.md"))
    slugs = frozenset(path.stem for path in paths)
    decisions_dir = root / "docs" / "decisions"
    items = [_read_item(path, slugs, decisions_dir) for path in paths]
    cyclic = _cyclic(items)
    items = [
        replace(item, problems=(*item.problems, CYCLE)) if item.slug in cyclic else item
        for item in items
    ]
    return sorted(items, key=lambda item: (_rank(item.priority), item.slug))


def list_items(root: Path) -> list[str]:
    """Slugs of every ``docs/backlog/*.md`` item under ``root``, by priority then slug."""
    return [item.slug for item in read_backlog(root)]


def _list_line(item: BacklogItem) -> str:
    """``  <slug>``, followed by ``  [<Size> <n>pt <state>]`` or ``  [<state>]``."""
    state = item.state
    if state is None:
        return f"  {item.slug}"
    if item.size is None:
        return f"  {item.slug}  [{state}]"
    return f"  {item.slug}  [{item.size} {item.points}pt {state}]"


def format_groups(items: list[BacklogItem]) -> str:
    """One block per non-empty priority group, invalid items last."""
    blocks: list[str] = []
    for priority in (*PRIORITIES, INVALID_PRIORITY):
        lines = [_list_line(item) for item in items if item.priority == priority]
        if lines:
            blocks.append("\n".join([f"{priority} ({len(lines)})", *lines]))
    return "\n\n".join(blocks)


def format_summary(items: list[BacklogItem]) -> str:
    """The count and points of the sized items, and of the ready ones among them."""
    sized = [item for item in items if item.sized]
    ready = [item for item in sized if item.state == READY]
    return (
        f"Sized: {len(sized)} items, {sum(item.points or 0 for item in sized)} points;"
        f" ready: {len(ready)} items, {sum(item.points or 0 for item in ready)} points"
    )


def render_list(items: list[BacklogItem], priority: str | None = None) -> str:
    """``format_groups`` of every item, or only ``priority``'s group (``"<Priority> (0)"`` when empty)."""
    if priority is None:
        groups = format_groups(items)
        if any(item.sized for item in items):
            return f"{groups}\n\n{format_summary(items)}"
        return groups
    return (
        format_groups([item for item in items if item.priority == priority])
        or f"{priority} (0)"
    )


def next_item(
    items: list[BacklogItem], budget: int, skip: frozenset[str] = frozenset()
) -> BacklogItem | None:
    """The first ready item of ``items``, in order, whose points fit ``budget``."""
    return next(
        (
            item
            for item in items
            if item.state == READY
            and item.slug not in skip
            and (item.points or 0) <= budget
        ),
        None,
    )


def parse_priority(text: str) -> str:
    """The ``PRIORITIES`` spelling of ``text``, matched case-insensitively."""
    for priority in PRIORITIES:
        if priority.lower() == text.lower():
            return priority
    raise ValueError(
        f"unknown priority {text!r}; expected one of: {', '.join(PRIORITIES)}"
    )


def parse_size(text: str) -> str:
    """The ``SIZE_POINTS`` spelling of ``text``, matched case-insensitively."""
    if text.upper() in SIZE_POINTS:
        return text.upper()
    raise ValueError(
        f"unknown size {text!r}; expected one of: {', '.join(SIZE_POINTS)}"
    )


def slugify(title: str) -> str:
    """Kebab-case ASCII slug of ``title``; raises ``ValueError`` when none can be built."""
    if "\n" in title or "\r" in title:
        raise ValueError(f"title {title!r} must be a single line")
    folded = "".join(
        " " if not char.isascii() and unicodedata.category(char)[0] in "PS" else char
        for char in unicodedata.normalize("NFKD", title)
        if not unicodedata.combining(char)
    )
    dropped = sorted({c for c in folded if not c.isascii() and not c.isspace()})
    if dropped:
        raise ValueError(
            f"title {title!r} has characters that cannot be slugged: {''.join(dropped)}"
        )
    ascii_title = folded
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
    if not slug:
        raise ValueError(
            f"title {title!r} has no ASCII letters or digits to build a slug from"
        )
    return slug


def new_item(
    root: Path,
    title: str,
    priority: str = "Unprioritized",
    size: str | None = None,
) -> Path:
    """Create ``docs/backlog/<kebab-slug>.md`` with header metadata and empty Problem and Outcome sections.

    Never overwrites an existing file and never creates ``docs/backlog/`` when missing.
    """
    title = title.strip()
    priority = parse_priority(priority)
    size = parse_size(size) if size else None
    path = root / "docs" / "backlog" / f"{slugify(title)}.md"
    if not path.parent.is_dir():
        raise FileNotFoundError(
            f"{path.parent.relative_to(root)}/ does not exist; create it to adopt a Backlog"
        )
    size_line = f"Size: {size}\n" if size else ""
    try:
        with path.open("x", encoding="utf-8") as handle:
            handle.write(
                f"# {title}\n\nPriority: {priority}\n{size_line}\n## Problem\n\n## Outcome\n"
            )
    except FileExistsError:
        raise FileExistsError(f"{path.relative_to(root)} already exists") from None
    return path


def _points(text: str) -> int:
    """``text`` as a whole number of points, zero or more, for argparse."""
    if not text.isascii() or not text.isdigit():
        raise argparse.ArgumentTypeError(f"{text!r} is not a whole number, 0 or more")
    return int(text)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List and file open backlog items.")
    parser.add_argument(
        "--root", type=Path, required=True, help="repository root holding docs/backlog/"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    list_parser = commands.add_parser(
        "list", help="print open items grouped by priority"
    )
    list_parser.add_argument(
        "priority",
        nargs="?",
        help=f"print only this priority's group: one of {', '.join(PRIORITIES)}"
        f" (case-insensitive). Items under {INVALID_PRIORITY!r} appear only in the"
        " unfiltered list.",
    )
    next_parser = commands.add_parser(
        "next",
        help="print '<slug> <Size> <points>' for the first ready item, by priority"
        " then slug, that fits a budget of points, or 'none'",
    )
    next_parser.add_argument(
        "points",
        type=_points,
        help="the points left in the budget; 0 prints 'none'",
    )
    next_parser.add_argument(
        "skip",
        nargs="*",
        help="slugs of items to pass over",
    )
    new_parser = commands.add_parser(
        "new", help="create docs/backlog/<slug>.md from a title"
    )
    new_parser.add_argument("title")
    new_parser.add_argument("priority", nargs="?", default="Unprioritized")
    new_parser.add_argument(
        "size",
        nargs="?",
        help=f"add a Size: line: one of {', '.join(SIZE_POINTS)} (case-insensitive)",
    )
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            priority = parse_priority(args.priority) if args.priority else None
            output = render_list(read_backlog(args.root), priority)
            if output:
                print(output)
        elif args.command == "next":
            items = read_backlog(args.root)
            errors = [
                f"error: {item.slug}: {problem}"
                for item in items
                for problem in item.problems
            ]
            slugs = {item.slug for item in items}
            errors += [
                f"error: unknown item {slug}" for slug in args.skip if slug not in slugs
            ]
            if errors:
                print("\n".join(errors), file=sys.stderr)
                return 1
            chosen = next_item(items, args.points, frozenset(args.skip))
            print(f"{chosen.slug} {chosen.size} {chosen.points}" if chosen else "none")
        else:
            priority = parse_priority(args.priority or "Unprioritized")
            size = parse_size(args.size) if args.size else None
            print(
                new_item(args.root, args.title, priority, size).relative_to(args.root)
            )
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
