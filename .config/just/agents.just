# agents — AI agent harness generation, parity, and drift tracking

# Installs cmux agent hooks; regenerates the machine-managed session bridges
# (~/.omp/agent/extensions/cmux-omp-session.ts et al.) that git now ignores
[group('agents')]
install-cmux-hooks:
    cmux hooks setup --yes

# Generates shared/native agent harness parity artifacts
[group('agents')]
harness-generate:
    python3 {{ justfile_directory() }}/scripts/agent-harnesses.py generate

# Applies the shared MCP set to Claude Code user scope (outside the dotfiles repo)
[group('agents')]
harness-mcp-apply:
    python3 {{ justfile_directory() }}/scripts/harness-apply.py mcp

# Applies the shared permission baseline to OMP's config.yml via `omp config set`
[group('agents')]
harness-perms-apply:
    python3 {{ justfile_directory() }}/scripts/harness-apply.py perms

# Validates shared/native agent harness parity artifacts
[group('agents')]
harness-check:
    python3 {{ justfile_directory() }}/scripts/agent-harnesses.py validate

# Fails when installed agy plugins drift from .agents/harness/agy-plugins.lock.json or the generated adapter
[group('agents')]
agy-plugins-check:
    python3 {{ justfile_directory() }}/scripts/agy-plugins.py check

# Installs the generated antigravity adapter into agy and prunes removed files
[group('agents')]
agy-plugins-install:
    python3 {{ justfile_directory() }}/scripts/agy-plugins.py install

# Reinstalls the adapter, then refreshes the lock file (bundled agy plugins update when agy itself upgrades)
[group('agents')]
agy-plugins-update:
    python3 {{ justfile_directory() }}/scripts/agy-plugins.py update

# Records installed agy plugin versions and the adapter hash in agy-plugins.lock.json
[group('agents')]
agy-plugins-lock:
    python3 {{ justfile_directory() }}/scripts/agy-plugins.py lock

# Reports gitignored harness config worth tracking (allowlist blind spots)
[group('agents')]
audit-ignored-config *ROOTS:
    python3 {{ justfile_directory() }}/scripts/audit-ignored-config.py {{ ROOTS }}

# Reports measured harness feature usage and friction from local session transcripts
[group('agents')]
harness-sessions *ARGS:
    python3 {{ justfile_directory() }}/scripts/harness-sessions.py {{ ARGS }}

# Appends a task outcome or scaffold firing record to ~/.local/state/flywheel/dotfiles/
[group('agents')]
flywheel-record *ARGS:
    python3 {{ justfile_directory() }}/scripts/flywheel-record.py {{ ARGS }}

# Prints the flywheel's aggregate Record/Learn/Prune/Tune report (counts only)
[group('agents')]
flywheel-report *ARGS:
    python3 {{ justfile_directory() }}/scripts/flywheel-report.py {{ ARGS }}

# Audits installed harness versions and parity gaps
[group('agents')]
harness-audit:
    python3 {{ justfile_directory() }}/scripts/agent-harnesses.py audit

# Re-verifies harness capability probes, records CLI versions, appends drift
[group('agents')]
harness-probe *ARGS:
    python3 {{ justfile_directory() }}/scripts/agent-harnesses.py probe {{ ARGS }}

# Shows recent harness capability drift, newest first
[group('agents')]
harness-drift *ARGS:
    python3 {{ justfile_directory() }}/scripts/agent-harnesses.py drift {{ ARGS }}

# Checks agentlink's project-tier links still match .agentlink/config.toml.
# Part of `just check`; CI does not run it.
[group('agents')]
agentlink-check:
    agentlink status --check --dir {{ justfile_directory() }}

# Applies agentlink's project-tier links per .agentlink/config.toml
[group('agents')]
agentlink-apply:
    agentlink apply --dir {{ justfile_directory() }}

# Runs Harbor evals for the shared agent harness
[group('agents')]
harness-evals:
    #!/usr/bin/env bash
    set -euo pipefail
    # Copy only these tracked harness files into the snapshot (evals/ is never included)
    SNAPSHOT_DIR="{{ justfile_directory() }}/.agents/harness/evals/harbor/harness-structure/environment/snapshot"
    rm -rf "$SNAPSHOT_DIR"
    mkdir -p "$SNAPSHOT_DIR"
    cd {{ justfile_directory() }}/.agents/harness
    cp -r README.md instructions.md adapters commands agents hooks \
          generated-paths.json self-improve-policy.json \
          "$SNAPSHOT_DIR/"
    # Run Harbor eval
    mise exec -- harbor run -p {{ justfile_directory() }}/.agents/harness/evals/harbor/harness-structure -a nop

# Rebuilds the graphify knowledge graph from scratch, rooted at this checkout.
# --code-only keeps it key-free (no LLM API key is set on this machine); docs
# and other non-code files enter the graph via `just graphify-semantic`.
[group('agents')]
[script]
graphify-reindex: && _graphify-pin
    rm -rf {{ justfile_directory() }}/graphify-out
    mise exec -- graphify extract {{ justfile_directory() }} --code-only --out {{ justfile_directory() }}

# Incremental re-index plus lessons refresh; driven daily by the
# at.phatbl.graphify-refresh LaunchAgent.
[group('agents')]
[script]
graphify-refresh: && _graphify-pin
    mise exec -- graphify update {{ justfile_directory() }}
    mise exec -- graphify reflect \
        --memory-dir {{ justfile_directory() }}/graphify-out/memory \
        --out {{ justfile_directory() }}/graphify-out/reflections/LESSONS.md \
        --graph {{ justfile_directory() }}/graphify-out/graph.json
    mise exec -- graphify check-update {{ justfile_directory() }}
    {{ just_executable() }} _graphify-sync-skill

# Adds the doc/paper/image layer the key-free rebuild skips. Uses the local
# Claude Code CLI as the backend, so it needs no API key, but it is a long LLM
# pass over the whole corpus - run it deliberately, never on a schedule.
[group('agents')]
graphify-semantic:
    mise exec -- graphify extract {{ justfile_directory() }} --backend claude-cli --out {{ justfile_directory() }}

# Reconciles the graphify-authored $HOME skill with the repo. When $live is a
# directory symlink to $repo (the current mise dot layout), check-update writes
# directly into the repo; we still strip the "Graphify Cloud" upsell in place
# via a temp file (never redirecting onto the same file being read, which
# truncates SKILL.md to 0 bytes). When check-update replaces the symlink with
# loose files, we copy them into the repo and re-deploy the symlink so
# `mise dot apply` is not blocked by loose files.
[script]
_graphify-sync-skill:
    #!/usr/bin/env bash
    set -euo pipefail
    live="$HOME/.agents/skills/graphify"
    repo="{{ justfile_directory() }}/.agents/skills/graphify"
    [ -e "$live/.graphify_version" ] || { echo "warning: graphify skill missing at $live; skipping skill sync" >&2; exit 0; }

    strip_skill() {
        local src="$1" dst="$2" tmp
        tmp="$(mktemp "$(dirname "$dst")/.SKILL.md.XXXXXX")"
        # Strip the tool-authored "Graphify Cloud" upsell section: edits
        # only in the repo would stick until the next graphifyy bump
        # re-vendors it here byte-for-byte.
        awk 'BEGIN{cut=0} /^## Graphify Cloud \(hosted\)$/ {cut=1; next} cut==1 && /^---$/ {cut=0; next} cut==0' "$src" \
            | awk '{if($0=="" && prev=="") next; print} {prev=$0}' > "$tmp" \
            || { rm -f "$tmp"; return 1; }
        if ! cmp -s "$tmp" "$dst" 2>/dev/null; then
            chmod 0644 "$tmp"
            mv "$tmp" "$dst"
        else
            rm -f "$tmp"
        fi
    }

    if [ "$live" -ef "$repo" ]; then
        [ -f "$repo/SKILL.md" ] && strip_skill "$repo/SKILL.md" "$repo/SKILL.md"
        rm -f "$live/SKILL.md.bak"
        exit 0
    fi

    targets=()
    for f in "$live/SKILL.md" "$live/.graphify_version" "$live"/references/*.md; do
        [ -e "$f" ] && ! [ -L "$f" ] || continue
        rel="${f#"$live"/}"
        mkdir -p "$repo/$(dirname "$rel")"
        if [ "$rel" = "SKILL.md" ]; then
            strip_skill "$f" "$repo/$rel"
        elif ! [ "$f" -ef "$repo/$rel" ]; then # purely defensive: only true for hardlinks, where cp would fail
            cp "$f" "$repo/$rel"
        fi
        targets+=("$f")
    done
    if [ "${#targets[@]}" -gt 0 ]; then
        mise dot apply --force --yes --quiet "$live"
        rm -f "$live/SKILL.md.bak"
        echo "graphify skill: captured ${#targets[@]} loose file(s) into the repo; review and commit .agents/skills/graphify/"
    fi

# Re-pins the sidecars the graphify skill reads. The skill resolves its
# interpreter through `uv tool run --from graphifyy` first and caches the
# absolute path in .graphify_python; that path dies on the next graphifyy
# version bump (it was still pinned to the removed 0.9.16 install while mise
# had 0.9.65). Rewriting both sidecars keeps the skill on the mise-pinned
# install and on the correct scan root.
[script]
_graphify-pin:
    mkdir -p {{ justfile_directory() }}/graphify-out
    printf '%s\n' "$(head -1 "$(mise which graphify)" | sed 's|^#!||')" > {{ justfile_directory() }}/graphify-out/.graphify_python
    printf '%s\n' "{{ justfile_directory() }}" > {{ justfile_directory() }}/graphify-out/.graphify_root
