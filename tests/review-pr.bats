#!/usr/bin/env bats
# review-pr.bats — Functional tests for the review-pr helper

load helpers/setup

SCRIPT="$HOME/scripts/review-pr.py"
NU_FUNCTION="$HOME/.config/nushell/autoload/review-pr.nu"

setup() {
  export REVIEW_PR_GETDITTO_ROOT="$BATS_TEST_TMPDIR/getditto"
  export REVIEW_PR_WORKTREE_ROOT="$BATS_TEST_TMPDIR/worktrees"
  export REVIEW_PR_CLONE_ROOT="$BATS_TEST_TMPDIR/github"
  export REVIEW_PR_SEARCH_ROOTS="$BATS_TEST_TMPDIR/search"
  export REVIEW_PR_THREAD_WINDOW=5
  export PATH="$BATS_TEST_TMPDIR/bin:$PATH"
  export REVIEW_PR_COMMAND_LOG="$BATS_TEST_TMPDIR/commands.log"
  export REVIEW_PR_GRAPHQL_RESPONSE='{"data":{"repository":{"pullRequest":{"baseRefName":"release/4.0","reviewThreads":{"pageInfo":{"hasNextPage":false,"endCursor":null},"nodes":[]}}}}}'
  export REVIEW_PR_GRAPHQL_RESPONSE_2=""
  export REVIEW_PR_INITIAL_HEAD="pr-head"
  export REVIEW_PR_FINAL_HEAD="pr-head"
  export REVIEW_PR_STATUS_OUTPUT=""
  export REVIEW_PR_IGNORED_OUTPUT=""
  export REVIEW_PR_OMP_STATUS=0
  export REVIEW_PR_OMP_INTERRUPT=0
  export REVIEW_PR_REMOVE_FAIL=0
  export REVIEW_PR_HEAD_READS="$BATS_TEST_TMPDIR/head-reads"
  export OMP_PROFILE=
  mkdir -p "$BATS_TEST_TMPDIR/bin"
  mkdir -p "$BATS_TEST_TMPDIR/search"
}

write_stub() {
  local name="$1"
  local body="$2"
  cat >"$BATS_TEST_TMPDIR/bin/$name" <<EOF
#!/usr/bin/env bash
set -euo pipefail
$body
EOF
  chmod +x "$BATS_TEST_TMPDIR/bin/$name"
}

write_review_stubs() {
  write_stub gh 'echo "gh $*" >> "$REVIEW_PR_COMMAND_LOG"
if [[ "$1 $2" == "repo clone" ]]; then
  mkdir -p "$4/.git"
elif [[ "$1 $2" == "api graphql" ]]; then
  if [[ " $* " == *" after="* && -n "$REVIEW_PR_GRAPHQL_RESPONSE_2" ]]; then
    printf "%s\n" "$REVIEW_PR_GRAPHQL_RESPONSE_2"
  else
    printf "%s\n" "$REVIEW_PR_GRAPHQL_RESPONSE"
  fi
fi'
  write_stub git 'echo "git $*" >> "$REVIEW_PR_COMMAND_LOG"
if [[ "$3" == "-c" ]]; then
  set -- "$1" "$2" "${@:5}"
fi
if [[ "$3" == "worktree" && "$4" == "add" ]]; then
  mkdir -p "$6"
elif [[ "$3" == "rev-parse" && "$4" == "HEAD" ]]; then
  reads=0
  if [[ -f "$REVIEW_PR_HEAD_READS" ]]; then
    reads=$(<"$REVIEW_PR_HEAD_READS")
  fi
  reads=$((reads + 1))
  printf "%s\n" "$reads" > "$REVIEW_PR_HEAD_READS"
  if [[ "$reads" -eq 1 ]]; then
    printf "%s\n" "$REVIEW_PR_INITIAL_HEAD"
  else
    printf "%s\n" "$REVIEW_PR_FINAL_HEAD"
  fi
elif [[ "$3" == "status" && "$4" == "--porcelain" ]]; then
  printf "%s" "$REVIEW_PR_STATUS_OUTPUT"
  if [[ " $* " == *" --ignored=matching "* ]]; then
    printf "%s" "$REVIEW_PR_IGNORED_OUTPUT"
  fi
elif [[ "$3" == "worktree" && "$4" == "remove" && "$REVIEW_PR_REMOVE_FAIL" -eq 1 ]]; then
  exit 1
elif [[ "$3" == "remote" && "$4" == "get-url" ]]; then
  if [[ -f "$2/.git/origin-url" ]]; then
    cat "$2/.git/origin-url"
  else
    exit 2
  fi
fi'
  write_stub omp 'printf "omp-arg:<%s>\n" "$@" >> "$REVIEW_PR_COMMAND_LOG"
printf "omp-env:<OMP_PROFILE=%s>\n" "${OMP_PROFILE-unset}" >> "$REVIEW_PR_COMMAND_LOG"
if [[ "$REVIEW_PR_OMP_INTERRUPT" -eq 1 ]]; then
  kill -INT "$PPID"
  exit 0
fi
exit "$REVIEW_PR_OMP_STATUS"'
}

@test "review-pr: clones an unknown owner into the shared clone root" {
  write_review_stubs

  run "$SCRIPT" "https://github.com/anthropics/claude-code/pull/77"

  [ "$status" -eq 0 ]
  grep -q "gh repo clone anthropics/claude-code $REVIEW_PR_CLONE_ROOT/anthropics/claude-code" "$REVIEW_PR_COMMAND_LOG"
  grep -q "^omp-arg:</skill:review-pr Review https://github.com/anthropics/claude-code/pull/77 against origin/release/4.0\." "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: accepts owner/repo#number shorthand" {
  write_review_stubs

  run "$SCRIPT" "anthropics/claude-code#5"

  [ "$status" -eq 0 ]
  grep -q "gh repo clone anthropics/claude-code $REVIEW_PR_CLONE_ROOT/anthropics/claude-code" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: reuses an existing clone found under the search roots" {
  write_review_stubs
  local existing="$REVIEW_PR_SEARCH_ROOTS/topic/widgets"
  mkdir -p "$existing/.git"
  printf 'git@github.com:getditto/widgets.git\n' >"$existing/.git/origin-url"

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  ! grep -q "gh repo clone" "$REVIEW_PR_COMMAND_LOG"
  grep -q "git -C $existing fetch origin +pull/123/head" "$REVIEW_PR_COMMAND_LOG"
  grep -q "git -C $existing -c filter.git-crypt.smudge=cat worktree add --detach" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: ignores a clone whose origin points elsewhere" {
  write_review_stubs
  local fork="$REVIEW_PR_SEARCH_ROOTS/topic/widgets"
  mkdir -p "$fork/.git"
  printf 'git@github.com:phatblat/widgets.git\n' >"$fork/.git/origin-url"

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  grep -q "gh repo clone getditto/widgets $REVIEW_PR_GETDITTO_ROOT/widgets" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr nushell function: forwards the PR reference" {
  local fake_home="$BATS_TEST_TMPDIR/home"
  mkdir -p "$fake_home/scripts"
  cat >"$fake_home/scripts/review-pr.py" <<'EOF'
#!/usr/bin/env bash
printf '<%s>\n' "$@"
EOF
  chmod +x "$fake_home/scripts/review-pr.py"

  run env HOME="$fake_home" nu --no-config-file -c "source '$NU_FUNCTION'; review-pr widgets#123"

  [ "$status" -eq 0 ]
  [ "$output" = "<widgets#123>" ]
}

@test "review-pr nushell function: no args prints usage" {
  run nu --no-config-file -c "source '$NU_FUNCTION'; review-pr"

  [ "$status" -eq 2 ]
  [[ "$output" == *"Usage: review-pr"* ]]
  [[ "$output" != *"--continue"* ]]
}

@test "review-pr: rejects the removed continue option" {
  run "$SCRIPT" --continue "widgets#123"

  [ "$status" -eq 2 ]
  [[ "$output" == *"Usage: review-pr"* ]]
  [[ "$output" != *"[--continue]"* ]]
}

@test "review-pr: clones, fetches both refs, and starts foreground OMP" {
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  grep -q "gh repo clone getditto/widgets $REVIEW_PR_GETDITTO_ROOT/widgets" "$REVIEW_PR_COMMAND_LOG"
  grep -q "git -C $REVIEW_PR_GETDITTO_ROOT/widgets fetch origin +pull/123/head:refs/remotes/origin/pr/123 +release/4.0:refs/remotes/origin/release/4.0" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<--cwd>" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<--add-dir>" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<$HOME/2ndBrain/daily-notes>" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "omp-arg:<--model>" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<--thinking>" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<high>" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<--no-prewalk>" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "omp-arg:<-p>" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "omp-arg:<--profile>" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-env:<OMP_PROFILE=>" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "omp-arg:<--print>" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q '^codex ' "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: leaves profile selection to omp via OMP_PROFILE" {
  export OMP_PROFILE=casper
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  ! grep -q "omp-arg:<--profile>" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "omp-arg:<casper>" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-env:<OMP_PROFILE=casper>" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: forwards model, thinking, and profile to omp" {
  write_review_stubs

  run "$SCRIPT" --model opus --thinking=low --profile work "widgets#123"

  [ "$status" -eq 0 ]
  grep -q "omp-arg:<--model>$" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<opus>$" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<--thinking>$" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<low>$" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<--profile>$" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<work>$" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: forwards flags adjacent to their values" {
  write_review_stubs

  run "$SCRIPT" --model opus --profile work "widgets#123"

  [ "$status" -eq 0 ]
  local forward="$(grep -n "omp-arg:<--model>$" "$REVIEW_PR_COMMAND_LOG" | cut -d: -f1)"
  local value="$(grep -n "omp-arg:<opus>$" "$REVIEW_PR_COMMAND_LOG" | cut -d: -f1)"
  [ "$forward" -gt 0 ]
  [ "$value" -eq $((forward + 1)) ]
}

@test "review-pr: passes --profile and leaves OMP_PROFILE untouched" {
  export OMP_PROFILE=personal
  write_review_stubs

  run "$SCRIPT" --profile work "widgets#123"

  [ "$status" -eq 0 ]
  grep -q "omp-arg:<--profile>$" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-arg:<work>$" "$REVIEW_PR_COMMAND_LOG"
  grep -q "omp-env:<OMP_PROFILE=personal>" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: defaults to high thinking without model or profile" {
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  local thinking="$(grep -n "omp-arg:<--thinking>$" "$REVIEW_PR_COMMAND_LOG" | cut -d: -f1)"
  local level="$(grep -n "omp-arg:<high>$" "$REVIEW_PR_COMMAND_LOG" | cut -d: -f1)"
  [ "$level" -eq $((thinking + 1)) ]
  ! grep -q "omp-arg:<--model>$" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "omp-arg:<--profile>$" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: accepts options after the PR reference" {
  write_review_stubs

  run "$SCRIPT" "widgets#123" --model opus

  [ "$status" -eq 0 ]
  grep -q "omp-arg:<opus>$" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr nushell wrappers forward options and reference unchanged" {
  local fake_home="$BATS_TEST_TMPDIR/home"
  mkdir -p "$fake_home/scripts"
  cat >"$fake_home/scripts/review-pr.py" <<'EOF'
#!/usr/bin/env bash
printf '<%s>\n' "$@"
EOF
  chmod +x "$fake_home/scripts/review-pr.py"

  run env HOME="$fake_home" nu --no-config-file -c "source '$NU_FUNCTION'; source '$HOME/.config/nushell/autoload/rpr.nu'; rpr --model opus --thinking low --profile work widgets#123"

  [ "$status" -eq 0 ]
  [ "$output" = "<--model>
<opus>
<--thinking>
<low>
<--profile>
<work>
<widgets#123>" ]
}

@test "review-pr: rejects missing option values" {
  for flag in --model --thinking --profile; do
    run "$SCRIPT" "$flag" "widgets#123"

    [ "$status" -eq 2 ]
    [[ "$output" == *"Usage: review-pr"* ]]
  done
  [ ! -s "$REVIEW_PR_COMMAND_LOG" ]
}

@test "review-pr: rejects and ignores unknown flags" {
  run "$SCRIPT" --bogus "widgets#123"

  [ "$status" -eq 2 ]
  [[ "$output" == *"Usage: review-pr"* ]]
  [ ! -s "$REVIEW_PR_COMMAND_LOG" ]
}

@test "review-pr: rejects extra positional arguments" {
  run "$SCRIPT" "widgets#123" "other#456"

  [ "$status" -eq 2 ]
  [[ "$output" == *"Usage: review-pr"* ]]
  [ ! -s "$REVIEW_PR_COMMAND_LOG" ]
}

@test "review-pr: supplies explicit PR, base, and review-only startup prompt" {
  export REVIEW_PR_GRAPHQL_RESPONSE='{"data":{"repository":{"pullRequest":{"baseRefName":"release/4.0","reviewThreads":{"pageInfo":{"hasNextPage":false,"endCursor":null},"nodes":[{"isResolved":false,"path":"src/quote file.ts","line":40,"originalLine":40,"startLine":7,"originalStartLine":11}]}}}}}'
  write_review_stubs

  run "$SCRIPT" "https://github.com/getditto/widgets/pull/123?ignored=true"

  [ "$status" -eq 0 ]
  grep -q '^omp-arg:</skill:review-pr Review https://github.com/getditto/widgets/pull/123 against origin/release/4.0\.' "$REVIEW_PR_COMMAND_LOG"
  grep -q 'run inline: already in a fresh review session' "$REVIEW_PR_COMMAND_LOG"
  grep -q 'review-only: do not edit files, commit, push, or post GitHub comments' "$REVIEW_PR_COMMAND_LOG"
  grep -Fq '"path":"src/quote file.ts","lines":[7,11,40]' "$REVIEW_PR_COMMAND_LOG"
  grep -Fq 'within ±5 lines' "$REVIEW_PR_COMMAND_LOG"
  grep -q 'remain interactive for follow-up' "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: paginates unresolved threads into the startup prompt" {
  export REVIEW_PR_GRAPHQL_RESPONSE='{"data":{"repository":{"pullRequest":{"baseRefName":"main","reviewThreads":{"pageInfo":{"hasNextPage":true,"endCursor":"next-page"},"nodes":[{"isResolved":false,"path":"src/first.ts","line":12}]}}}}}'
  export REVIEW_PR_GRAPHQL_RESPONSE_2='{"data":{"repository":{"pullRequest":{"baseRefName":"main","reviewThreads":{"pageInfo":{"hasNextPage":false,"endCursor":null},"nodes":[{"isResolved":false,"path":"src/second.ts","originalLine":27},{"isResolved":true,"path":"src/resolved.ts","line":9}]}}}}}'
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [ "$(grep -c 'gh api graphql' "$REVIEW_PR_COMMAND_LOG")" -eq 2 ]
  grep -Fq '"path":"src/first.ts","lines":[12]' "$REVIEW_PR_COMMAND_LOG"
  grep -Fq '"path":"src/second.ts","lines":[27]' "$REVIEW_PR_COMMAND_LOG"
  ! grep -Fq 'src/resolved.ts' "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: removes an unchanged worktree without force" {
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [[ "$output" != *"Worktree retained:"* ]]
  grep -q "worktree remove $REVIEW_PR_WORKTREE_ROOT/review-pr-widgets-123-" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "worktree remove --force" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: retains an interactively edited worktree" {
  export REVIEW_PR_STATUS_OUTPUT=" M src/widget.ts"
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [[ "$output" == *"Worktree retained:"* ]]
  ! grep -q "worktree remove" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: retains commits made during follow-up" {
  export REVIEW_PR_FINAL_HEAD="new-head"
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [[ "$output" == *"Worktree retained:"* ]]
  ! grep -q "worktree remove" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: retains ignored files made during follow-up" {
  export REVIEW_PR_IGNORED_OUTPUT="!! .env"
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [[ "$output" == *"Worktree retained:"* ]]
  grep -q "status --porcelain --ignored=matching" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "worktree remove" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: retains the worktree when OMP fails" {
  export REVIEW_PR_OMP_STATUS=23
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 23 ]
  [[ "$output" == *"Command failed (23): omp"* ]]
  [[ "$output" == *"Worktree retained:"* ]]
  ! grep -q "worktree remove" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: retains the worktree when OMP is interrupted" {
  export REVIEW_PR_OMP_INTERRUPT=1
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 130 ]
  [[ "$output" == *"Review interrupted"* ]]
  [[ "$output" == *"Worktree retained:"* ]]
  ! grep -q "worktree remove" "$REVIEW_PR_COMMAND_LOG"
}

@test "review-pr: retains a worktree when safe cleanup refuses" {
  export REVIEW_PR_REMOVE_FAIL=1
  write_review_stubs

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [[ "$output" == *"Worktree retained:"* ]]
  grep -q "worktree remove $REVIEW_PR_WORKTREE_ROOT/review-pr-widgets-123-" "$REVIEW_PR_COMMAND_LOG"
  ! grep -q "worktree remove --force" "$REVIEW_PR_COMMAND_LOG"
  compgen -G "$REVIEW_PR_WORKTREE_ROOT/review-pr-widgets-123-*" >/dev/null
}
