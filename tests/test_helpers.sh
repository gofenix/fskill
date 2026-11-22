#!/usr/bin/env bash
# Shared helpers for tests/test_*.sh. Source this file from each test:
#
#     SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
#     source "$SCRIPT_DIR/test_helpers.sh"
#
# Sets ROOT to the repo root and provides:
#   make_tmpdir   - mktemp -d that auto-cleans on EXIT
#   copy_repo     - clone working tree (sans .git) into a target dir
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export ROOT

_FSKILL_TEST_TMPDIRS=()

_cleanup_tmpdirs() {
  # Trap runs at EXIT so the final command's status becomes the script's exit
  # status. Empty-array iteration under `set -e` would otherwise leak a non-zero
  # status from `[ -n "" ]`; the explicit `return 0` guards against that.
  local dir
  for dir in ${_FSKILL_TEST_TMPDIRS[@]+"${_FSKILL_TEST_TMPDIRS[@]}"}; do
    [ -n "$dir" ] && [ -d "$dir" ] && rm -rf "$dir"
  done
  return 0
}
trap _cleanup_tmpdirs EXIT

make_tmpdir() {
  local dir
  dir=$(mktemp -d)
  _FSKILL_TEST_TMPDIRS+=("$dir")
  printf '%s\n' "$dir"
}

# Fixture: the standard 3-section AGENTS.md (Project / Verification /
# Boundaries) that the agent-context and maintainability smokes both need.
write_standard_agents_md() {
  local file="$1"
  local boundary="${2:-Do not rewrite unrelated modules.}"
  printf '%s\n' \
    '## Project' \
    'Repository Map: src contains runtime code.' \
    '## Verification' \
    'Run `make test` before handoff.' \
    '## Boundaries' \
    "$boundary" \
    > "$file"
}

copy_repo() {
  local dest="$1"
  mkdir -p "$dest"
  # Mirror the packager's file set (tracked + untracked-unignored): smokes test
  # the current worktree, but gitignored junk (dist/, __pycache__, local caches)
  # must not leak into the copy and diverge it from what actually ships.
  ( cd "$ROOT" && git ls-files --cached --others --exclude-standard -z | tar --null -cf - -T - ) | ( cd "$dest" && tar -xf - )
}
