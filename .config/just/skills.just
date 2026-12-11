# skills — lock-tracked skill installs via the skills CLI and skills-lock.json

skills_cli := "mise exec -- skills"

# Reports lock-tracked skills with a newer upstream commit; exits 1 when any (network, not part of `just check`)
[group('skills')]
skills-check:
    {{ skills_cli }} check

# Updates lock-tracked skills (all, or the named ones), undoes the agent-dir symlinks the CLI plants under .claude/skills, regenerates pointers, and shows the diff to review before committing
[group('skills')]
skills-update *names:
    {{ skills_cli }} update -p -y {{ names }}
    find {{ justfile_directory() }}/.claude/skills -maxdepth 1 -type l -delete
    git -C {{ justfile_directory() }} checkout -- .claude/skills
    just harness-generate
    git -C {{ justfile_directory() }} --no-pager diff --stat -- .agents/skills .claude/skills skills-lock.json

# Restores every lock-tracked skill from skills-lock.json without changing it
[group('skills')]
skills-restore:
    {{ skills_cli }} install --frozen-lockfile -a codex
