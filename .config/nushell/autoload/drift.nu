# drift - Commit pending harness drift captures with the standard message
# Dependencies:
#   - git: inspect and commit the drift capture paths

# Paths the harness drift capture rewrites.
def drift-paths [] {
    ["docs/harness" "docs/agent-harnesses.json" "docs/agent-harnesses.md"]
}

# Commit only the harness drift capture files (docs/harness/**, docs/agent-harnesses.*) as "chore: capture harness drift".
# Other staged or modified files are left untouched.
export def drift [
    --dry-run  # list the files that would be committed; creates no commit
] {
    let paths = (drift-paths)
    let changed = (^git status --porcelain=v1 -- ...$paths | lines | each {|l| $l | str substring 3.. })
    if ($changed | is-empty) {
        print "drift: no harness drift changes to commit"
        return
    }
    if $dry_run {
        $changed | each {|f| print $f } | ignore
        return
    }
    ^git add -- ...$paths
    ^git commit --message "chore: capture harness drift" -- ...$paths
}
