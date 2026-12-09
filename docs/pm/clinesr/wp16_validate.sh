#!/usr/bin/env bash
# Revision 5: consumer/CPU categories, risk precision, metadata loss and phase budgets.
# Image-default refinement is explicitly deferred; no UNKNOWN is silently upgraded.
# Read an existing small summary; no image access, collection or target execution.
set -euo pipefail
tool=''
report=''
while (($#)); do
    case "$1" in
        --tool|--report)
            if (($# < 2)); then printf '%s\n' 'Missing argument' >&2; exit 2; fi
            if [[ "$1" == --tool ]]; then tool=$2; else report=$2; fi
            shift 2;;
        *) printf '%s\n' 'Use --tool DIRECTORY --report DIRECTORY' >&2; exit 2;;
    esac
done
if [[ -z "$report" || -z "$tool" || ! -r "$tool/scripts/analysis_summary.py" ]]; then
    printf '%s\n' 'Matching tool and report directories are required' >&2
    exit 2
fi
exec python3 -B -E "$tool/scripts/analysis_summary.py" --report "$report" --plan-exchange
