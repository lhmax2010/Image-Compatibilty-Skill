#!/usr/bin/env python3
"""Render current entry documents from the Skill VERSION; no historical edits."""
from pathlib import Path
import argparse
ROOT=Path(__file__).resolve().parents[1]
TARGETS={
 'QUICK_START.md':'docs/current/QUICK_START.root.template.md',
 '.agents/skills/tizen-image-compatibility/references/QUICK_START.md':'docs/current/QUICK_START.skill.template.md',
 'docs/production-readiness/PRODUCTION_READINESS.md':'docs/current/PRODUCTION_READINESS.template.md',
}
def sync(root=ROOT,check=False):
    version=(root/'.agents/skills/tizen-image-compatibility/VERSION').read_text().strip();bad=[]
    for target,source in TARGETS.items():
        text=(root/source).read_text().replace('@VERSION@',version).replace('@FAMILY@',version.split('-')[0])
        if check:
            if not (root/target).is_file() or (root/target).read_text()!=text:bad.append(target)
        else:(root/target).write_text(text)
    return bad
if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    bad=sync(check=args.check)
    if bad:raise SystemExit('STALE_CURRENT_DOCUMENTS: '+', '.join(bad))
