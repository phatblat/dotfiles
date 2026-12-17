#!/usr/bin/env bash
#
# mask-pi-settings.sh — git "clean" filter for ~/.pi/agent/settings.json
#
# Copyright: Ben Chatelain. MIT
#
# Pi rewrites `lastChangelogVersion` into ~/.pi/agent/settings.json (without a
# trailing newline) whenever the CLI upgrades across releases. Because
# ~/.pi/agent/settings.json is symlinked into the repository, every Pi version
# bump dirties git state and trips harness parity checks.
#
# This filter runs when git reads the working tree into a blob (add/status/
# diff) and strips the lastChangelogVersion field while emitting jq's standard
# trailing newline, so the committed blob stays stable across upgrades. It only
# rewrites what git stores; the on-disk file Pi reads is never touched.
#
# Deletion is safe: Pi treats an absent lastChangelogVersion key as unset and
# records the current release locally on next launch without affecting runtime
# provider, model, or extension settings.
#
# Wiring (installed by `just git-filters`, not committed to .git/config):
#   .gitattributes:  .pi/agent/settings.json filter=pi-settings
#   git config filter.pi-settings.clean  ~/scripts/mask-pi-settings.sh
#   git config filter.pi-settings.smudge cat
#   git config filter.pi-settings.required true
#
set -euo pipefail

jq -S 'del(.lastChangelogVersion)'
