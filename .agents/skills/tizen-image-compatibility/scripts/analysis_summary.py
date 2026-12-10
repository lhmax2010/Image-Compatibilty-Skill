#!/usr/bin/env python3
"""Print count-only layers and path-free selected decoder identity from run-summary.json."""
import argparse
import json
from compat.layer_summary import read_summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',required=True)
    parser.add_argument('--plan-exchange',action='store_true')
    args=parser.parse_args()
    try:result=read_summary(args.report)
    except (OSError,ValueError,RuntimeError) as error:
        print('LAYER_SUMMARY_UNAVAILABLE '+type(error).__name__)
        return 3
    print(json.dumps(result,sort_keys=True))
    if args.plan_exchange:
        from compat.plan_exchange import export_report,print_block
        try:plan=export_report(args.report)
        except (OSError,ValueError,RuntimeError) as error:
            print('PLAN_EXCHANGE_UNAVAILABLE '+type(error).__name__);return 3
        print('PLAN_EXCHANGE_BEGIN');print_block(plan);print('PLAN_EXCHANGE_END')
    return 0


if __name__=='__main__':raise SystemExit(main())
