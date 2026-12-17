#!/usr/bin/env bash
set -euo pipefail

SCRIPT_PATH="${BASH_SOURCE[0]}"
case "$SCRIPT_PATH" in
  */*) SCRIPT_BASE="${SCRIPT_PATH%/*}" ;;
  *) SCRIPT_BASE="." ;;
esac
SCRIPT_DIR="$(cd "$SCRIPT_BASE" && pwd -P)"
# shellcheck source=skills/health/scripts/health-runtime.sh
source "$SCRIPT_DIR/health-runtime.sh"
run_health_check "$SCRIPT_DIR/check_maintainability.py" "$@"
