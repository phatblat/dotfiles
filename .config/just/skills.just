# skills — lock-tracked skill installs via the skills CLI and skills-lock.json

skills_cli := "mise exec -- skills"

# CI: check.yml (skills-drift job)
# Fails when a lock-tracked skill has an upstream update, drifted locally from its lock hash, or could not be fetched (network, not part of `just check`)
[group('skills')]
skills-check:
    {{ skills_cli }} check -p

# Updates lock-tracked skills (all, or the named ones) and shows the diff to review before committing
[group('skills')]
skills-update *names:
    {{ skills_cli }} update -p -y {{ names }}
    # `skills update` has no -a flag: it detects Claude Code from the .claude dir and
    # replaces each updated .claude/skills/<name>/ pointer dir with a symlink into
    # .agents/skills. Delete those symlinks before harness-generate, which would write
    # through them onto the real skills; checkout only restores tracked pointer dirs and
    # never touches untracked symlinks (new upstream skills).
    find {{ justfile_directory() }}/.claude/skills -maxdepth 1 -type l -delete
    git -C {{ justfile_directory() }} checkout -- .claude/skills
    {{ just_executable() }} harness-generate
    git -C {{ justfile_directory() }} --no-pager diff --stat -- .agents/skills .claude/skills skills-lock.json
    git -C {{ justfile_directory() }} status --short

# Restores every lock-tracked skill from skills-lock.json without changing it
[group('skills')]
skills-restore:
    # -a codex limits the install to the universal .agents/skills tree; without it the
    # CLI also detects Claude Code and plants .claude/skills symlinks.
    {{ skills_cli }} install --frozen-lockfile -a codex
