# Dependencies:
#   functions: none
#   builtins:  path join
#   externals: ~/scripts/review-loop.py

# review-loop - Repeat review, post, resolve, and CI-fix on a PR you own until a round limit or no blocking finding remains.
#
# Options (all optional, forwarded to review-loop.py):
#   --max-rounds <n>        Maximum review rounds (default: 3)
#   --until <severity>      Stop when no finding at or above high|medium|low remains (default: high)
#   --model <model>         OMP model (default: OMP profile's configured model)
#   --review-model <model>  Model for the review subagent, via omp --slow (default: OMP's slow role)
#   --thinking <level>      OMP thinking level (default: high)
#   --profile <profile>     OMP profile (default: $OMP_PROFILE)
#
# Example: review-loop --max-rounds 5 --until medium widgets#123
export def --wrapped 'review-loop' [...rest: string] {
    ^($nu.home-dir | path join "scripts" "review-loop.py") ...$rest
}
