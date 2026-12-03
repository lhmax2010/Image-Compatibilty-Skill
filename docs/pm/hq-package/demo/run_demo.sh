#!/usr/bin/env bash
# Static HQ demonstration. Run from any directory with a new output directory.
set -euo pipefail
exec python3 "$(dirname "$0")/scenarios.py" "${1:-compat-demo}" "${@:2}"
