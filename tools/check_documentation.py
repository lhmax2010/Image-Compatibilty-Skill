#!/usr/bin/env python3
"""Check actual relative navigation links, including historical relocations."""
from pathlib import Path
import re,subprocess,urllib.parse
from sync_current_docs import ROOT,TARGETS,sync
LINK=re.compile(r'(?<!!)\[[^\]\n]+\]\(([^)\s]+)(?:\s+[^)]*)?\)')
def missing(root=ROOT):
    names=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','*.md'],cwd=root,text=True).splitlines()
    virtual={source:target for target,source in TARGETS.items()};bad=[]
    for name in sorted(set(names)):
        p=root/name
        if not p.is_file():continue
        context=root/virtual.get(name,name)
        text=re.sub(r'(?ms)^```.*?^```[^\n]*$','',p.read_text(errors='replace'))
        for match in LINK.finditer(text):
            href=match[1].strip('<>');url=urllib.parse.urlsplit(href)
            if url.scheme or url.netloc or not url.path or url.path.startswith('/'):continue
            if name=='docs/pm/hq-package/README.template.md' and url.path.startswith('tizen-image-compatibility/'):
                target=root/'.agents/skills'/urllib.parse.unquote(url.path)
            else:target=context.parent/urllib.parse.unquote(url.path)
            if not target.exists():
                # These two links belong to the generated HQ layout, not the
                # repository layout. The producer is checked, not silently ignored.
                generated={'tizen-image-compatibility/examples/hash-exchange/README.md':'hash-exchange',
                           'tizen-image-compatibility/examples/index.html':'index.html'}
                producer=root/'docs/pm/hq-package/demo/scenarios.py'
                token=generated.get(url.path) if name=='docs/pm/hq-package/README.template.md' else None
                if not (token and producer.is_file() and token in producer.read_text()):bad.append((name,href))
    return bad
if __name__=='__main__':
    errors=sync(check=True)+[name+': '+href for name,href in missing()]
    if errors:raise SystemExit('\n'.join(errors))
    print('PASS current document versions and all tracked Markdown relative file links')
