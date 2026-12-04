#!/usr/bin/env bash
# =============================================================================
# Claude Code Hook: PreCompact
# =============================================================================
# Préserve le contexte Git important avant la compaction.
#
# Copyright: Delanoe Pirard / Aedelon. Apache 2.0
# =============================================================================

set -euo pipefail

input="$(cat || true)"
target_cwd="$PWD"
if command -v jq >/dev/null 2>&1 && [ -n "$input" ]; then
    payload_cwd="$(jq -r '.cwd // empty' <<<"$input" 2>/dev/null || printf '')"
    if [ -n "$payload_cwd" ] && [ -d "$payload_cwd" ]; then
        target_cwd="$payload_cwd"
    fi
fi

summary="modified files, branches, pending tasks"
if git -C "$target_cwd" rev-parse --git-dir >/dev/null 2>&1; then
    uncommitted=$(git -C "$target_cwd" status --short 2>/dev/null | wc -l | tr -d ' ')
    branch=$(git -C "$target_cwd" branch --show-current 2>/dev/null || true)
    if [ "$uncommitted" -gt 0 ]; then
        summary="${uncommitted} uncommitted file(s) on ${branch:-detached HEAD}, pending tasks"
    fi
fi

if [ -f "$HOME/scripts/flywheel-record.py" ]; then
    python3 "$HOME/scripts/flywheel-record.py" scaffold \
        --scaffold claude-pre-compact \
        --harness claude \
        --detail "$summary" >/dev/null 2>&1 || true
fi

if command -v jq >/dev/null 2>&1; then
    jq -nc --arg msg "📝 Compacting - Preserving: ${summary}." '{systemMessage: $msg}'
else
    printf '{"systemMessage":"📝 Compacting - Preserving: %s."}\n' "$summary"
fi

exit 0
