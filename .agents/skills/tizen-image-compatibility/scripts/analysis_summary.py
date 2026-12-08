#!/usr/bin/env python3
"""Print count-only layer observations from an existing run-summary.json."""
import argparse
import json
from compat.layer_summary import read_summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',required=True)
    args=parser.parse_args()
    try:result=read_summary(args.report)
    except (OSError,ValueError,RuntimeError) as error:
        print('LAYER_SUMMARY_UNAVAILABLE '+type(error).__name__)
        return 3
    print(json.dumps(result,sort_keys=True))
    return 0


if __name__=='__main__':raise SystemExit(main())
