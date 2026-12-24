# Short alias for editing a file using VISUAL or EDITOR
export def e [path?: string = "."] {
    # Split on whitespace so VISUAL="zed --wait" becomes ["zed", "--wait"]
    let editor = if ($env.VISUAL? != null) { $env.VISUAL } else { $env.EDITOR }
        | str trim | split row ' ' | where ($it | is-not-empty)
    run-external ($editor | first) ...($editor | skip 1) $path
}
