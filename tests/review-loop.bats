#!/usr/bin/env bats
# review-loop.bats — Functional tests for the review-loop launcher

load helpers/setup

SCRIPT="$HOME/scripts/review-loop.py"
NU_FUNCTION="$HOME/.config/nushell/autoload/review-loop.nu"
PR_URL="https://github.com/getditto/widgets/pull/123"

setup() {
  export REVIEW_PR_GETDITTO_ROOT="$BATS_TEST_TMPDIR/getditto"
  export REVIEW_PR_WORKTREE_ROOT="$BATS_TEST_TMPDIR/worktrees"
  export REVIEW_PR_CLONE_ROOT="$BATS_TEST_TMPDIR/github"
  export REVIEW_PR_SEARCH_ROOTS="$BATS_TEST_TMPDIR/search"
  export PATH="$BATS_TEST_TMPDIR/bin:$PATH"
  export REVIEW_LOOP_COMMAND_LOG="$BATS_TEST_TMPDIR/commands.log"
  export REVIEW_LOOP_PR_JSON='{"headRefName":"feat/x","isCrossRepository":false,"state":"OPEN","assignees":[{"login":"phatblat"}]}'
  export REVIEW_LOOP_LOGIN="phatblat"
  export REVIEW_LOOP_WORKTREE_LIST=""
  export REVIEW_LOOP_STATUS_OUTPUT=""
  export REVIEW_LOOP_LOCAL_BRANCH=1
  export REVIEW_LOOP_UNPUSHED=0
  export REVIEW_LOOP_AHEAD=0
  export REVIEW_LOOP_OMP_STATUS=0
  export REVIEW_LOOP_MERGE_FAIL=0
  export OMP_PROFILE=
  mkdir -p "$BATS_TEST_TMPDIR/bin" "$BATS_TEST_TMPDIR/search/widgets/.git"
  printf 'git@github.com:getditto/widgets.git\n' >"$BATS_TEST_TMPDIR/search/widgets/.git/origin-url"
  write_loop_stubs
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

write_loop_stubs() {
  write_stub gh 'echo "gh $*" >> "$REVIEW_LOOP_COMMAND_LOG"
if [[ "$1 $2" == "pr view" ]]; then
  printf "%s\n" "$REVIEW_LOOP_PR_JSON"
elif [[ "$1 $2" == "api user" ]]; then
  printf "%s\n" "$REVIEW_LOOP_LOGIN"
fi'
  write_stub git 'echo "git $*" >> "$REVIEW_LOOP_COMMAND_LOG"
if [[ "$3" == "-c" ]]; then
  set -- "$1" "$2" "${@:5}"
fi
case "$3 $4" in
  "worktree add")
    for arg in "$@"; do
      if [[ "$arg" == "$REVIEW_PR_WORKTREE_ROOT"/* ]]; then mkdir -p "$arg"; fi
    done ;;
  "worktree list") printf "%s" "$REVIEW_LOOP_WORKTREE_LIST" ;;
  "status --porcelain") printf "%s" "$REVIEW_LOOP_STATUS_OUTPUT" ;;
  "rev-parse --verify")
    if [[ "$REVIEW_LOOP_LOCAL_BRANCH" -eq 1 ]]; then exit 0; else exit 1; fi ;;
  "merge --ff-only")
    if [[ "$REVIEW_LOOP_MERGE_FAIL" -eq 1 ]]; then exit 1; fi ;;
  "rev-list --count")
    if grep -q "omp-arg:" "$REVIEW_LOOP_COMMAND_LOG"; then
      printf "%s\n" "$REVIEW_LOOP_UNPUSHED"
    else
      printf "%s\n" "$REVIEW_LOOP_AHEAD"
    fi ;;
  "remote get-url")
    if [[ -f "$2/.git/origin-url" ]]; then cat "$2/.git/origin-url"; else exit 2; fi ;;
esac'
  write_stub omp 'printf "omp-arg:<%s>\n" "$@" >> "$REVIEW_LOOP_COMMAND_LOG"
exit "$REVIEW_LOOP_OMP_STATUS"'
}

assert_omp_never_ran() {
  ! grep -q "omp-arg:" "$REVIEW_LOOP_COMMAND_LOG" 2>/dev/null
}

# A worktree list that has feat/x checked out at $BATS_TEST_TMPDIR/wt.
checked_out_worktree() {
  mkdir -p "$BATS_TEST_TMPDIR/wt"
  REVIEW_LOOP_WORKTREE_LIST="$(printf 'worktree %s/search/widgets\nHEAD abc\nbranch refs/heads/main\n\nworktree %s/wt\nHEAD def\nbranch refs/heads/feat/x\n\n' "$BATS_TEST_TMPDIR" "$BATS_TEST_TMPDIR")"
  export REVIEW_LOOP_WORKTREE_LIST
}

@test "review-loop: defaults launch the skill with the PR URL" {
  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  grep -qF "omp-arg:</skill:review-loop $PR_URL --max-rounds 3 --until high>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<--thinking>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<high>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<--no-prewalk>" "$REVIEW_LOOP_COMMAND_LOG"
  ! grep -q "omp-arg:<--model>" "$REVIEW_LOOP_COMMAND_LOG"
  ! grep -q "omp-arg:<--slow>" "$REVIEW_LOOP_COMMAND_LOG"
  ! grep -q "omp-arg:<--profile>" "$REVIEW_LOOP_COMMAND_LOG"
  ! grep -q "omp-arg:<-p>" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: forwards round limit and severity" {
  run "$SCRIPT" --max-rounds 5 --until medium "widgets#123"

  [ "$status" -eq 0 ]
  grep -qF "omp-arg:</skill:review-loop $PR_URL --max-rounds 5 --until medium>" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: maps model options onto omp flags" {
  run "$SCRIPT" --model opus --review-model gpt --thinking low --profile work "widgets#123"

  [ "$status" -eq 0 ]
  grep -q "omp-arg:<--model>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<opus>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<--slow>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<gpt>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<low>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<--profile>" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "omp-arg:<work>" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: rejects invalid arguments with usage" {
  local args
  for args in "--max-rounds 0 widgets#123" "--max-rounds x widgets#123" "--until critical widgets#123" "" "widgets#123 extra" "--bogus widgets#123"; do
    run "$SCRIPT" $args
    [ "$status" -eq 2 ]
    [[ "$output" == *"Usage: review-loop"* ]]
  done
  assert_omp_never_ran
}

@test "review-loop: refuses a pull request that is not open" {
  export REVIEW_LOOP_PR_JSON='{"headRefName":"feat/x","isCrossRepository":false,"state":"MERGED","assignees":[{"login":"phatblat"}]}'

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"Pull request is not open."* ]]
  assert_omp_never_ran
}

@test "review-loop: refuses a pull request assigned to someone else" {
  export REVIEW_LOOP_PR_JSON='{"headRefName":"feat/x","isCrossRepository":false,"state":"OPEN","assignees":[{"login":"octocat"}]}'

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [ "$output" = "review-loop only runs on pull requests assigned to you (phatblat); $PR_URL is assigned to octocat. Use review-pr for a read-only review." ]
  ! grep -q "git .* fetch" "$REVIEW_LOOP_COMMAND_LOG"
  ! grep -q "worktree" "$REVIEW_LOOP_COMMAND_LOG"
  assert_omp_never_ran
}

@test "review-loop: refuses an unassigned pull request" {
  export REVIEW_LOOP_PR_JSON='{"headRefName":"feat/x","isCrossRepository":false,"state":"OPEN","assignees":[]}'

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"is assigned to no one"* ]]
  assert_omp_never_ran
}

@test "review-loop: shared assignment matches the login case-insensitively" {
  export REVIEW_LOOP_PR_JSON='{"headRefName":"feat/x","isCrossRepository":false,"state":"OPEN","assignees":[{"login":"octocat"},{"login":"PhatBlat"}]}'

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  grep -q "omp-arg:<--cwd>" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: the assignee refusal wins over the fork refusal" {
  export REVIEW_LOOP_PR_JSON='{"headRefName":"feat/x","isCrossRepository":true,"state":"OPEN","assignees":[{"login":"octocat"}]}'

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"only runs on pull requests assigned to you"* ]]
  [[ "$output" != *"fork"* ]]
}

@test "review-loop: refuses a fork pull request" {
  export REVIEW_LOOP_PR_JSON='{"headRefName":"feat/x","isCrossRepository":true,"state":"OPEN","assignees":[{"login":"phatblat"}]}'

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"review-loop cannot push to a fork pull request."* ]]
  assert_omp_never_ran
}

@test "review-loop: creates a tracking worktree when the head branch is absent" {
  export REVIEW_LOOP_LOCAL_BRANCH=0

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  grep -qE "worktree add --track -b feat/x $REVIEW_PR_WORKTREE_ROOT/review-loop-widgets-123-[^ ]+ origin/feat/x" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: reuses an existing local branch and fast-forwards it" {
  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  grep -qE "worktree add $REVIEW_PR_WORKTREE_ROOT/review-loop-widgets-123-[^ ]+ feat/x" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "merge --ff-only origin/feat/x" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: removes its worktree and reports a diverged local branch" {
  export REVIEW_LOOP_MERGE_FAIL=1

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"has diverged from origin/feat/x"* ]]
  grep -qE "worktree remove --force $REVIEW_PR_WORKTREE_ROOT/review-loop-widgets-123-" "$REVIEW_LOOP_COMMAND_LOG"
  assert_omp_never_ran
}

@test "review-loop: reuses a clean worktree that already has the branch" {
  checked_out_worktree

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  ! grep -q "worktree add" "$REVIEW_LOOP_COMMAND_LOG"
  grep -q "merge --ff-only origin/feat/x" "$REVIEW_LOOP_COMMAND_LOG"
  grep -qF "omp-arg:<$BATS_TEST_TMPDIR/wt>" "$REVIEW_LOOP_COMMAND_LOG"
  ! grep -q "worktree remove" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: refuses a dirty worktree that already has the branch" {
  checked_out_worktree
  export REVIEW_LOOP_STATUS_OUTPUT=" M file.txt"

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"$BATS_TEST_TMPDIR/wt"* ]]
  [[ "$output" == *"commit or stash"* ]]
  assert_omp_never_ran
}

@test "review-loop: refuses an existing worktree that is ahead of origin" {
  checked_out_worktree
  export REVIEW_LOOP_AHEAD=2

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"ahead of origin/feat/x"* ]]
  assert_omp_never_ran
}

@test "review-loop: removes a created worktree whose local branch is ahead of origin" {
  export REVIEW_LOOP_AHEAD=2

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 1 ]
  [[ "$output" == *"ahead of origin/feat/x"* ]]
  grep -q "worktree remove" "$REVIEW_LOOP_COMMAND_LOG"
  assert_omp_never_ran
}

@test "review-loop: removes the worktree it created when clean and pushed" {
  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  grep -qE "worktree remove $REVIEW_PR_WORKTREE_ROOT/review-loop-widgets-123-[^ ]+$" "$REVIEW_LOOP_COMMAND_LOG"
  ! grep -q "worktree remove --force" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: retains the worktree when commits are unpushed" {
  export REVIEW_LOOP_UNPUSHED=1

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [[ "$output" == *"Worktree retained: $REVIEW_PR_WORKTREE_ROOT/review-loop-widgets-123-"* ]]
  ! grep -q "worktree remove" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: retains the worktree when it is dirty" {
  export REVIEW_LOOP_STATUS_OUTPUT=" M file.txt"

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 0 ]
  [[ "$output" == *"Worktree retained:"* ]]
  ! grep -q "worktree remove" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop: retains the worktree and propagates a failing omp" {
  export REVIEW_LOOP_OMP_STATUS=3

  run "$SCRIPT" "widgets#123"

  [ "$status" -eq 3 ]
  [[ "$output" == *"Worktree retained:"* ]]
  ! grep -q "worktree remove" "$REVIEW_LOOP_COMMAND_LOG"
}

@test "review-loop nushell function: forwards arguments" {
  local fake_home="$BATS_TEST_TMPDIR/home"
  mkdir -p "$fake_home/scripts"
  cat >"$fake_home/scripts/review-loop.py" <<'EOF'
#!/usr/bin/env bash
printf '<%s>\n' "$@"
EOF
  chmod +x "$fake_home/scripts/review-loop.py"

  run env HOME="$fake_home" nu --no-config-file -c "source '$NU_FUNCTION'; review-loop --max-rounds 2 widgets#123"

  [ "$status" -eq 0 ]
  [ "$output" = "$(printf '<--max-rounds>\n<2>\n<widgets#123>')" ]
}

@test "review-loop nushell function: no args prints usage" {
  run nu --no-config-file -c "source '$NU_FUNCTION'; review-loop"

  [ "$status" -eq 2 ]
  [[ "$output" == *"Usage: review-loop"* ]]
}
