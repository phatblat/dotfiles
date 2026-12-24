#!/usr/bin/env bash
# PostToolUseFailure — Log tool failures for debugging
# Receives tool_name, error via stdin JSON

set -euo pipefail

command -v jq >/dev/null 2>&1 || exit 0

INPUT=$(cat || true)
TOOL_NAME=$(printf '%s' "$INPUT" | jq -r '(.tool_name // "unknown") | tostring | gsub("\\s+"; " ") | .[0:128]' 2>/dev/null || true)
TOOL_NAME="${TOOL_NAME:-unknown}"
ERROR=$(printf '%s' "$INPUT" | jq -r '(.error // .stderr // "no details") | tostring | gsub("\\s+"; " ") | .[0:200]' 2>/dev/null || true)
ERROR="${ERROR:-no details}"

LOG_DIR="$HOME/.claude/logs"
mkdir -p "$LOG_DIR"
LOG_FILE="$LOG_DIR/tool-failures.log"

# Rotate log if > 1MB
if [ -f "$LOG_FILE" ] && [ "$(stat -f%z "$LOG_FILE" 2>/dev/null || stat -c%s "$LOG_FILE" 2>/dev/null)" -gt 1048576 ]; then
  mv "$LOG_FILE" "$LOG_FILE.old"
fi

printf '[%s] FAIL tool=%s error=%s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$TOOL_NAME" "$ERROR" >> "$LOG_FILE"
