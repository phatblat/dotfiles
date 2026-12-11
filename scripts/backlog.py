#!/usr/bin/env python3
"""List and file open backlog items.

``just backlog`` (alias ``just bl``; recipes in .config/just/backlog.just) passes
the repository root explicitly with ``--root``.
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path


def list_items(root: Path) -> list[str]:
    """Slugs of every ``docs/backlog/*.md`` item under ``root``, alphabetically.

    Order is the Roadmap's; this listing deliberately carries none.
    """
    return sorted(path.stem for path in (root / "docs" / "backlog").glob("*.md"))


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


def new_item(root: Path, title: str) -> Path:
    """Create ``docs/backlog/<kebab-slug>.md`` with a title and empty Problem and Outcome sections; never overwrite or create the directory.

    The optional trailing ``## Notes`` section of SKILL.md's skeleton is deliberately omitted; add it by hand when needed.
    """
    title = title.strip()
    path = root / "docs" / "backlog" / f"{slugify(title)}.md"
    if not path.parent.is_dir():
        raise FileNotFoundError(
            f"{path.parent.relative_to(root)}/ does not exist; create it to adopt a Backlog"
        )
    try:
        with path.open("x") as handle:
            handle.write(f"# {title}\n\n## Problem\n\n## Outcome\n")
    except FileExistsError:
        raise FileExistsError(f"{path.relative_to(root)} already exists") from None
    return path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="List and file open backlog items.")
    parser.add_argument(
        "--root", type=Path, required=True, help="repository root holding docs/backlog/"
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="print the slug of every open item")
    new_parser = commands.add_parser(
        "new", help="create docs/backlog/<slug>.md from a title"
    )
    new_parser.add_argument("title")
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            for slug in list_items(args.root):
                print(slug)
        else:
            print(new_item(args.root, args.title).relative_to(args.root))
    except (ValueError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
