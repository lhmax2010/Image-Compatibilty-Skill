#!/usr/bin/env bash
# Native later-candidate wrapper: matching engine required for R16 metadata loss and both scoped comparisons.
# All outputs are confined by the shipped validator.
set -euo pipefail
tool=''
args=("$@")
while (($#)); do
    if [[ "$1" == --tool ]]; then
        if (($# < 2)); then printf '%s\n' 'Missing tool argument' >&2; exit 2; fi
        tool=$2
        shift 2
    else shift; fi
done
if [[ -z "$tool" || ! -r "$tool/scripts/vd_validate.py" ]]; then
    printf '%s\n' 'A matching extracted tool directory is required' >&2
    exit 2
fi
if ! command -v python3 >/dev/null; then printf '%s\n' 'Python 3 is required' >&2; exit 2; fi
exec python3 -B -E "$tool/scripts/vd_validate.py" "${args[@]}"
