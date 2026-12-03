#!/usr/bin/env bash
# Build the HQ delivery from committed sources and publish only after acceptance.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
exec python3 "$(dirname "$0")/build_hq_package.py" "$@"
