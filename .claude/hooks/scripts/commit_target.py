#!/usr/bin/env python3
# Find the literal `git [-C path ...] commit` target in an untrusted command string.
# Copyright: Ben Chatelain. MIT.

from __future__ import annotations

import os
import re
import shlex

_BOUNDARY_CHARS = set(";&|\n")
# Words that may precede a command without changing which repo it targets.
_PREFIX_WORDS = {"sudo", "command", "exec", "time", "then", "do", "else", "elif", "if", "while", "until", "!", "{", "("}
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
# Global git options that take no operand.
_FLAG_OPTIONS = {
    "--no-pager",
    "--paginate",
    "-p",
    "-P",
    "--no-optional-locks",
    "--no-replace-objects",
    "--literal-pathspecs",
    "--no-literal-pathspecs",
    "--glob-pathspecs",
    "--noglob-pathspecs",
    "--icase-pathspecs",
}


def _is_dynamic(argument: str) -> bool:
    return not argument or any(mark in argument for mark in ("$", "`"))


def _resolve(base: str, argument: str) -> str | None:
    if _is_dynamic(argument):
        return None
    return os.path.abspath(os.path.join(base, os.path.expanduser(argument)))


def commit_target(command: str, cwd: str) -> str | None:
    """Find literal `git [global options] commit` at a shell command boundary.

    Newlines and `; & |` start a new command. Leading `VAR=val`, `sudo`, and
    `then`-style words are skipped, `git -c k=v`, `--no-pager` and friends are
    accepted, `-C` operands are `~`-expanded, and a preceding `cd <dir>` moves
    the directory later commands resolve against. Dynamic operands and unknown
    git options return None.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|\n")
    lexer.whitespace_split = True
    lexer.whitespace = " \t\r"
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return None
    current: str | None = cwd
    at_boundary = True
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token and set(token) <= _BOUNDARY_CHARS:
            at_boundary = True
            index += 1
            continue
        if at_boundary and (_ASSIGNMENT.match(token) or token in _PREFIX_WORDS):
            index += 1
            continue
        if at_boundary and token == "cd" and index + 1 < len(tokens):
            argument = tokens[index + 1]
            if set(argument) <= _BOUNDARY_CHARS:
                current = cwd
            else:
                current = _resolve(current, argument) if current is not None else None
                index += 1
        elif at_boundary and token == "git":
            target = current
            index += 1
            while index < len(tokens):
                option = tokens[index]
                if option == "-C":
                    if index + 1 >= len(tokens) or target is None:
                        return None
                    target = _resolve(target, tokens[index + 1])
                    if target is None:
                        return None
                    index += 2
                elif option == "-c":
                    if index + 1 >= len(tokens):
                        return None
                    index += 2
                elif option in _FLAG_OPTIONS:
                    index += 1
                else:
                    break
            if index < len(tokens) and tokens[index] == "commit":
                return target
        at_boundary = False
        index += 1
    return None


# `git commit` options that consume the next argument when not given as `--opt=value`.
_LONG_VALUE_OPTIONS = {
    "--message",
    "--file",
    "--author",
    "--date",
    "--template",
    "--cleanup",
    "--reuse-message",
    "--reedit-message",
    "--fixup",
    "--squash",
    "--trailer",
    "--pathspec-from-file",
}
# Short options that take a value, attached (`-mmsg`) or as the next argument (`-m msg`).
_SHORT_VALUE_OPTIONS = set("mFCct")


def _commit_bypasses_hooks(tokens: list[str]) -> bool:
    """True when the segment is a `git commit` that skips pre-commit hooks or HK."""
    assignments: list[str] = []
    index = 0
    while index < len(tokens) and (_ASSIGNMENT.match(tokens[index]) or tokens[index] in _PREFIX_WORDS):
        if _ASSIGNMENT.match(tokens[index]):
            assignments.append(tokens[index])
        index += 1
    if index >= len(tokens) or tokens[index] != "git":
        return False
    index += 1
    while index < len(tokens):
        option = tokens[index]
        if option in ("-C", "-c"):
            index += 2
        elif option in _FLAG_OPTIONS:
            index += 1
        else:
            break
    if index >= len(tokens) or tokens[index] != "commit":
        return False
    if "HK=0" in assignments:
        return True
    args = tokens[index + 1 :]
    position = 0
    while position < len(args):
        arg = args[position]
        position += 1
        if arg == "--":
            break
        if arg == "--no-verify":
            return True
        if arg.startswith("--"):
            if arg in _LONG_VALUE_OPTIONS:
                position += 1
            continue
        if arg.startswith("-") and len(arg) > 1:
            for offset, flag in enumerate(arg[1:], start=1):
                if flag == "n":
                    return True
                if flag in _SHORT_VALUE_OPTIONS:
                    if offset == len(arg) - 1:
                        position += 1
                    break
                if flag in "Su":
                    break
    return False


def commit_skips_hooks(command: str) -> bool:
    """True when any `git commit` in `command` skips git's pre-commit hook.

    Detects `--no-verify`, short-option clusters containing `-n`, and a leading
    `HK=0` assignment (the hk hook command is `test "${HK:-1}" = "0" || hk run ...`).
    Values of `-m`/`-F`/etc. are skipped, so `-m "-n"` is not a bypass.
    """
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|\n")
    lexer.whitespace_split = True
    lexer.whitespace = " \t\r"
    lexer.commenters = ""
    try:
        tokens = list(lexer)
    except ValueError:
        return False
    segment: list[str] = []
    for token in [*tokens, ";"]:
        if token and set(token) <= _BOUNDARY_CHARS:
            if segment and _commit_bypasses_hooks(segment):
                return True
            segment = []
        else:
            segment.append(token)
    return False


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "--skips-hooks":
        sys.exit(0 if commit_skips_hooks(sys.argv[2]) else 1)
    result = commit_target(sys.argv[1], sys.argv[2])
    if result is not None:
        print(result)
