# prmux - Open a cmux workspace per open PR of mine: omp left, PR review + post findings right
# Dependencies:
#   - gh (GitHub CLI): list my open and draft PRs in the cwd's repo
#   - wt (github.com/phatblat/wt): resolve or create each PR branch's worktree
#   - cmux: create the workspace and its right split
#   - fzf: pick PRs when none are named

# My open and draft PRs in the cwd's repo.
def prmux-my-prs [] {
    ^gh pr list --author "@me" --state open --limit 200 --json number,title,headRefName,isDraft | from json
}

# fzf multi-select; returns the picked PR numbers (empty on cancel or no match).
def prmux-pick [prs: table] {
    let lines = ($prs | each {|p| $"($p.number)\t(if $p.isDraft { 'draft' } else { 'open' })\t($p.headRefName)\t($p.title)" } | str join "\n")
    let picked = ($lines | ^fzf --multi --delimiter "\t" --with-nth "1,2,4" --prompt "prmux> " | complete)
    if $picked.exit_code != 0 { return [] }
    $picked.stdout | lines | each {|l| $l | split row "\t" | first | into int }
}

# Directories cmux workspaces in this window are already in.
def prmux-open-dirs [] {
    ^cmux workspace list --json | from json | get workspaces | each {|w| $w.current_directory? } | compact
}

# Open a cmux workspace per chosen PR: omp on the left, `/skill:review-pr` then `/pr-post-review-findings` on the right.
export def prmux [
    ...numbers: int  # PR numbers to open (default: pick with fzf)
    --all  # open every one of my open and draft PRs without picking
    --dry-run  # print what would open; creates no worktree or workspace
] {
    if $all and ($numbers | is-not-empty) {
        error make {msg: "prmux: pass PR numbers or --all, not both"}
    }
    let prs = (prmux-my-prs)
    if ($prs | is-empty) {
        print "prmux: no open or draft PRs authored by you in this repo"
        return
    }
    let selected = if $all {
        $prs
    } else if ($numbers | is-not-empty) {
        let mine = ($prs | get number)
        let missing = ($numbers | where {|n| $n not-in $mine })
        if ($missing | is-not-empty) {
            error make {msg: $"prmux: not one of your open PRs here: ($missing | each { into string } | str join ', ')"}
        }
        $prs | where number in $numbers
    } else {
        let picked = (prmux-pick $prs)
        $prs | where number in $picked
    }
    let open_dirs = (prmux-open-dirs)
    let action = if $dry_run { "path" } else { "switch" }
    for pr in $selected {
        let n = $pr.number
        let wt = (^wt $action $pr.headRefName | complete)
        if $wt.exit_code != 0 {
            print -e $"prmux: #($n): wt ($action) ($pr.headRefName) failed: ($wt.stderr | str trim)"
            continue
        }
        let dir = ($wt.stdout | str trim | lines | last)
        if $dir in $open_dirs {
            print $"#($n): a workspace is already open at ($dir); skipped"
            continue
        }
        let review = $'cd "($dir)"; omp "/skill:review-pr pr://($n)" "/pr-post-review-findings"'
        if $dry_run {
            print $"#($n) ($pr.title)\n  dir:   ($dir)\n  left:  omp\n  right: ($review)"
            continue
        }
        let created = (^cmux new-workspace --name $"#($n) ($pr.title)" --description $pr.headRefName --cwd $dir --command "omp" --focus false | complete)
        if $created.exit_code != 0 {
            print -e $"prmux: #($n): cmux new-workspace failed: ($created.stderr | str trim)"
            continue
        }
        let m = ($created.stdout | parse --regex '(?<ref>workspace:\d+)')
        if ($m | is-empty) {
            print -e $"prmux: #($n): no workspace ref in cmux output: ($created.stdout | str trim)"
            continue
        }
        let ws = ($m | first | get ref)
        let split = (^cmux new-split right --workspace $ws --command $review --focus false | complete)
        if $split.exit_code != 0 {
            print -e $"prmux: #($n): cmux new-split failed in ($ws): ($split.stderr | str trim)"
            continue
        }
        print $"#($n): ($ws) ($dir)"
    }
}
