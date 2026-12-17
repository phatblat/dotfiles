## Bash tool usage

NEVER prefix shell commands with `cd <path> &&`. Omit `cwd` when running in the startup directory; when a prompt assigns a worktree or repository root different from the startup directory, pass that path as the bash tool's `cwd` parameter on every call.
