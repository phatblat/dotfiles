# git — hooks, clean filters, and GitHub CLI extensions

# GitHub CLI extensions manifest file (one OWNER/REPO per line, read by install-gh-extensions)

gh_extensions_manifest := '.config/gh/extensions.txt'

# Installs GitHub CLI extensions from manifest file
[group('git')]
[script]
install-gh-extensions:
    set -euo pipefail
    manifest="{{ gh_extensions_manifest }}"
    # A missing manifest is a no-op, not a failure
    if [[ ! -f "$manifest" ]]; then
        exit 0
    fi
    # Installed repos: `gh extension list` is tab-separated with no header row
    installed=$(gh extension list 2>/dev/null | awk -F'\t' '{print $2}' || echo "")
    # Read manifest and install missing extensions
    while IFS= read -r line; do
        # Skip empty lines and comments
        [[ -z "$line" || "$line" =~ ^# ]] && continue
        repo="$line"
        # Check if already installed
        if grep -qxF "$repo" <<<"$installed"; then
            echo "✓ $repo already installed"
        else
            echo "Installing $repo..."
            gh extension install "$repo"
        fi
    done < "$manifest"

# Lists installed gh extensions with newer versions available
[group('git')]
outdated-gh-extensions:
    -gh extension upgrade --all --dry-run

# Upgrades every installed gh extension
[group('git')]
upgrade-gh-extensions:
    gh extension upgrade --all

# Installs git hooks with hk (steps live in hk.pkl)
[group('git')]
[script]
git-hooks:
    hk install --mise
    # GUI git clients (e.g. Fork) run hooks via a bare `sh -c` that inherits
    # launchd's minimal PATH, not an interactive shell's PATH — so the
    # literal `mise` hk writes into hook.hk-pre-commit.command only resolves
    # from a terminal. Rewrite it to mise's absolute path (resolved here,
    # from an interactive-shell context) so the hook fires from any invoker.
    mise_bin="$(command -v mise)"
    current="$(git config --local --get hook.hk-pre-commit.command)"
    # hk >= 2.14 may already write a path-qualified mise (~/.local/bin/mise);
    # only rewrite when the command invokes a bare `mise`.
    if [[ "$current" != *"/mise x -- "* ]]; then
        patched="${current/mise x -- hk run pre-commit --from-hook/$mise_bin x -- hk run pre-commit --from-hook}"
    else
        patched="$current"
    fi
    git config --local hook.hk-pre-commit.command "$patched"
    echo "Git hooks installed by hk (hook.hk-pre-commit.command in .git/config, using absolute mise path: $mise_bin)"
    primary="$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"
    git config --local hook.dotfiles-apply.command "$primary/scripts/home-apply-hook"
    git config --local --replace-all hook.dotfiles-apply.event post-checkout
    git config --local --add hook.dotfiles-apply.event post-merge
    git config --local --add hook.dotfiles-apply.event post-commit
    git config --local --add hook.dotfiles-apply.event post-rewrite
    echo "Git hook 'dotfiles-apply' installed (re-runs mise dot apply after checkout/merge/commit/rewrite in $primary)"

# Installs git clean filters that strip churn/secrets before staging (see .gitattributes)
[group('git')]
git-filters:
    git config --local filter.codex-config.clean {{ justfile_directory() }}/scripts/mask-codex-state.sh
    git config --local filter.codex-config.smudge {{ justfile_directory() }}/scripts/restore-codex-trust.sh
    git config --local filter.codex-config.required true
    git config --local filter.oc-config.clean {{ justfile_directory() }}/scripts/mask-oc-config.sh
    git config --local filter.oc-config.smudge cat
    git config --local filter.oc-config.required true
    git config --local filter.yaml-normalize.clean {{ justfile_directory() }}/scripts/normalize-yaml-ws.sh
    git config --local filter.yaml-normalize.smudge cat
    git config --local filter.yaml-normalize.required true
    git config --local filter.antigravity-settings.clean {{ justfile_directory() }}/scripts/mask-antigravity.sh
    git config --local filter.antigravity-settings.smudge cat
    git config --local filter.antigravity-settings.required true
    git config --local filter.claude-json.clean {{ justfile_directory() }}/scripts/mask-claude-json.sh
    git config --local filter.claude-json.smudge cat
    git config --local filter.claude-json.required true
    git config --local filter.claude-desktop-config.clean {{ justfile_directory() }}/scripts/mask-claude-desktop.sh
    git config --local filter.claude-desktop-config.smudge cat
    git config --local filter.claude-desktop-config.required true
    git config --local filter.gemini-config.clean {{ justfile_directory() }}/scripts/mask-gemini-config.sh
    git config --local filter.gemini-config.smudge cat
    git config --local filter.gemini-config.required true
    git config --local filter.pi-settings.clean {{ justfile_directory() }}/scripts/mask-pi-settings.sh
    git config --local filter.pi-settings.smudge cat
    git config --local filter.pi-settings.required true
    @echo "Git filter 'codex-config' installed (masks ~/.codex/config.toml churn, restores real hook trust hashes on checkout)"
    @echo "Git filter 'oc-config' installed (strips ~/.oc/config.json api_key)"
    @echo "Git filter 'yaml-normalize' installed (strips trailing whitespace from ~/.omp/agent/config.yml)"
    @echo "Git filter 'antigravity-settings' installed (strips trustedWorkspaces from ~/.gemini/antigravity-cli/settings.json)"
    @echo "Git filter 'claude-json' installed (allowlists MCP fields from ~/.claude.json)"
    @echo "Git filter 'claude-desktop-config' installed (strips UI state from ~/Library/Application Support/Claude/claude_desktop_config.json)"
    @echo "Git filter 'gemini-config' installed (blanks plugin installedFrom.version, drops sidecars and userSettings.remoteControlHostname in ~/.gemini/config/config.json)"
    @echo "Git filter 'pi-settings' installed (strips lastChangelogVersion from ~/.pi/agent/settings.json)"

# Re-stages clean-filtered paths so `git status` stops reporting phantom edits
#
# `git status` is stat-based: when a filtered file's size changes it reports
# `M` without ever running the clean filter, while `git diff` applies the
# filter and correctly reports nothing. Re-adding the path re-runs the filter
# and refreshes the index stat cache, which clears the phantom.
#
# Because `git add` also stages genuine edits to allowlisted fields, this
# reports anything that survived the filter instead of swallowing it.
[group('git')]
[script]
git-normalize:
    set -euo pipefail
    # Discover filtered paths from the attributes themselves, so this never
    # drifts from .gitattributes or from the git-filters recipe above.
    paths=()
    names=()
    while IFS= read -r -d '' path \
       && IFS= read -r -d '' _attr \
       && IFS= read -r -d '' value; do
        [[ "$value" == "unspecified" || "$value" == "unset" ]] && continue
        paths+=("$path")
        names+=("$value")
    done < <(git ls-files -z | git check-attr --stdin -z filter)

    if [[ ${#paths[@]} -eq 0 ]]; then
        echo "No clean-filtered paths are tracked."
        exit 0
    fi

    # Staging without the filters installed would commit the raw file — which
    # for oc-config means a live API key. Refuse rather than leak.
    missing=()
    while IFS= read -r name; do
        git config --get "filter.${name}.clean" >/dev/null || missing+=("$name")
    done < <(printf '%s\n' "${names[@]}" | sort -u)
    if [[ ${#missing[@]} -gt 0 ]]; then
        echo "error: clean filter(s) not installed: ${missing[*]}" >&2
        echo "       run \`just git-filters\` first; staging now would commit unmasked content" >&2
        exit 1
    fi

    git add -- "${paths[@]}"

    if git diff --cached --quiet -- "${paths[@]}"; then
        echo "✓ ${#paths[@]} filtered path(s) normalized — all churn, nothing staged"
    else
        echo "⚠ real changes survived the filter and are now staged for review:"
        git diff --cached --stat -- "${paths[@]}"
    fi

# Machine-local file that holds user.signingkey (untracked, gitignored; included by .config/git/config)

git_config_local := env("HOME") / ".config/git/config.local"

# Each machine has its own GPG key, so the key lives in an untracked include
# rather than the tracked global config. Setting writes only config.local.

# Shows the effective user.signingkey, or with KEY sets it in the machine-local git config
[group('git')]
[script]
git-signingkey $key='':
    set -euo pipefail
    file="{{ git_config_local }}"
    if [[ -n "$key" ]]; then
        git config --file "$file" user.signingkey "$key"
        echo "✓ user.signingkey set in $file"
    fi
    if ! effective="$(git config --show-origin --get user.signingkey)"; then
        echo "user.signingkey is unset (git will sign with the key matching the committer email)"
        echo "set one with: just git-signingkey <KEYID>"
        exit 0
    fi
    echo "$effective"
    value="${effective##*$'\t'}"
    if gpg --list-secret-keys "$value" >/dev/null 2>&1; then
        echo "✓ secret key present in this keyring"
    else
        echo "⚠ no secret key for $value in this keyring; signed commits will fail" >&2
    fi
