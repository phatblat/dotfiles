# ~/.zshenv - the one zsh startup file that cannot move: zsh reads it from
# $HOME before anything else. It only redirects the rest of startup
# (.zshenv, .zprofile, .zshrc, .zlogin) to $ZDOTDIR under XDG_CONFIG_HOME.

# Exported for every process zsh starts: LaunchAgents and `$SHELL -c` probes
# run `zsh -l -c`. Derived from HOME unconditionally so a HOME-remapped shell
# (wt shell, `just test`) points at its own .config, never the real one.
export XDG_CONFIG_HOME="$HOME/.config"

export ZDOTDIR="$XDG_CONFIG_HOME/zsh"
. "$ZDOTDIR/.zshenv"
