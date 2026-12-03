#!/usr/bin/env bash
# image_pair_check.sh v2: compare the packages installed in two image builds (GCC baseline vs LLVM candidate).
# For each build: finds its product repo (BUILD/repos/product/<arch>/packages/), its own base repo (from the build data,
# falling back to SHARED_BASE_URL with a warning), and the image package list (BUILD/IMAGE_DIR/*.packages).
# Downloads only the RPMs installed in the image (repodata index; HTML listing as fallback), then runs the skill.
# Read-only towards the servers. Writes only under WORK. Never runs target binaries.
# Usage: image_pair_check.sh SKILL_DIR WORK BASE_BUILD_URL CAND_BUILD_URL IMAGE_DIR SHARED_BASE_URL
#   URLs and IMAGE_DIR end with '/'. Output: WORK/RESULT.txt (counts only). Exit 0 = report produced, 4 = stopped.
set -u
SKILL=$1; WORK=$2; BURL=$3; CURL=$4; IMG=$5; SHARED=$6; ARCH=${ARCH:-armv7l}
mkdir -p "$WORK" || exit 4
WORK=$(readlink -f "$WORK"); RES=$WORK/RESULT.txt
export TMPDIR=$WORK/tmp; mkdir -p "$TMPDIR"
exec > >(tee "$RES") 2>&1
say(){ echo "$*"; }
stop(){ say "STOP: $*"; say "END OF IMAGE PAIR CHECK"; exit 4; }
mask(){ sed -E 's#//[^/@]*@#//***@#'; }
get(){ curl -fsS --max-time 300 "$@"; }
say "IMAGE PAIR CHECK v2 $(date -u +%FT%TZ)"
say "tool: $(cat "$SKILL/VERSION" 2>/dev/null || echo missing)"
[ -f "$SKILL/scripts/tizen_compat.py" ] || stop "tool not found"
FREE=$(df -BG --output=avail "$WORK" | tail -1 | tr -dc 0-9); say "free_gb=$FREE"
[ "$FREE" -ge "${MIN_FREE_GB:-30}" ] || stop "less than ${MIN_FREE_GB:-30} GB free"

cat > "$WORK/index.py" <<'PY'
import sys,re,gzip,io,urllib.request,xml.etree.ElementTree as ET
# index.py MODE ...
#   repo REPO_URL OUT      -> OUT lines: name<TAB>arch<TAB>absolute_url  (repodata, else HTML listing)
#   select LIST OUT PROD_INDEX BASE_INDEX -> OUT lines: url ; prints counts
def fetch(u):
    with urllib.request.urlopen(u,timeout=300) as r: return r.read()
def repo(url,out):
    rows=[]; how='repodata'
    try:
        md=ET.fromstring(fetch(url+'repodata/repomd.xml')); ns={'r':'http://linux.duke.edu/metadata/repo'}
        loc=[d.find('r:location',ns).get('href') for d in md.findall('r:data',ns) if d.get('type')=='primary'][0]
        raw=fetch(url+loc); raw=gzip.decompress(raw) if loc.endswith('.gz') else raw
        c='{http://linux.duke.edu/metadata/common}'
        for _,e in ET.iterparse(io.BytesIO(raw)):
            if e.tag==c+'package':
                rows.append((e.findtext(c+'name'),e.findtext(c+'arch'),url+e.find(c+'location').get('href'))); e.clear()
    except Exception:
        how='listing'; rows=[]
        for sub in ('armv7l/','noarch/','aarch64/','i686/','x86_64/'):
            try: page=fetch(url+sub).decode('utf-8','replace')
            except Exception: continue
            for f in re.findall(r'href="([^"/?]+\.rpm)"',page):
                m=re.match(r'(.+)-[^-]+-[^-]+\.([^.]+)\.rpm$',urllib.request.unquote(f))
                if m: rows.append((m[1],m[2],url+sub+f))
    rows=[r for r in rows if not re.search(r'-debug(info|source)$',r[0] or '')]
    open(out,'w').write(''.join(f'{n}\t{a}\t{u}\n' for n,a,u in rows))
    print(f'repo_index method={how} packages={len(rows)}')
def names(path):
    out=set()
    for line in open(path,errors='replace'):
        t=line.split()
        if not t or t[0].startswith('#'): continue
        a=re.sub(r'\.(armv7l|armv7hl|aarch64|noarch|x86_64|i686|i586)$','',t[0])
        out.add(a); out.add(re.sub(r'-[^-]+-[^-]+$','',a))
    return out
def select(lst,out,prod,base):
    want=names(lst); listed=sum(1 for l in open(lst,errors='replace') if l.split() and not l.startswith('#'))
    idx={}
    for src,path in (('base',base),('product',prod)):
        for l in open(path):
            n,a,u=l.rstrip('\n').split('\t'); idx.setdefault(n,{})[src]=u   # product overrides base
    hit_p=hit_b=0; urls=[]
    for n in sorted(want & idx.keys()):
        u=idx[n].get('product') or idx[n].get('base'); urls.append(u)
        if 'product' in idx[n]: hit_p+=1
        else: hit_b+=1
    open(out,'w').write(''.join(u+'\n' for u in urls))
    print(f'image_list_lines={listed} selected={len(urls)} from_product={hit_p} from_base={hit_b} listed_but_not_found={listed-len(urls)}')
{'repo':lambda a:repo(*a),'select':lambda a:select(*a)}[sys.argv[1]](sys.argv[2:])
PY

side(){ # $1 label, $2 build URL
  local L=$1 B=$2 P BASEURL LIST x
  say "== $L"
  P="${B}repos/product/$ARCH/packages/"
  python3 "$WORK/index.py" repo "$P" "$WORK/$L-product.idx" || stop "$L product index failed"
  [ "$(wc -l < "$WORK/$L-product.idx")" -gt 0 ] || stop "$L product repo has no binary RPMs at $(echo "$P" | mask)"
  # own base repo: build dir first, then base URLs named in the build data
  BASEURL=""
  for x in "${B}repos/base/$ARCH/packages/" $(for f in $(get "${B}builddata/" 2>/dev/null | grep -o 'href="[^"?/]*\.\(xml\|conf\|link\)"' | cut -d'"' -f2); do get "${B}builddata/$f" 2>/dev/null; done | grep -oE 'https?://[^"<> ]*/repos/base/[^"<> ]*' | sed -E "s#@ARCH@#$ARCH#g; s#(/repos/base/[^/]+/packages/).*#\1#" | grep -v '@' | sort -u); do
    x="${x%/}/"
    if get "${x}repodata/repomd.xml" >/dev/null 2>&1 || get "${x}$ARCH/" 2>/dev/null | grep -q '\.rpm"'; then BASEURL=$x; break; fi
  done
  if [ -n "$BASEURL" ]; then say "$L base_repo=own $(echo "$BASEURL" | mask)"; else BASEURL=$SHARED; say "$L base_repo=FALLBACK_SHARED_LATEST $(echo "$BASEURL" | mask) (WARNING: not this build's snapshot)"; fi
  python3 "$WORK/index.py" repo "$BASEURL" "$WORK/$L-base.idx" || stop "$L base index failed"
  LIST=$(get "${B}$IMG" | grep -o 'href="[^"/?]*\.packages"' | cut -d'"' -f2 | head -1)
  [ -n "$LIST" ] || stop "$L image package list not found"
  get -o "$WORK/$L.private.packages" "${B}$IMG$LIST" || stop "$L image package list download failed"
  python3 "$WORK/index.py" select "$WORK/$L.private.packages" "$WORK/$L.urls" "$WORK/$L-product.idx" "$WORK/$L-base.idx"
  say "$L product_url=$(echo "$P" | mask)"
}
say "### A. locate repositories and image package lists"
side gcc "$BURL"; side llvm "$CURL"

say "### B. download installed packages only $(date -u +%T)"
for L in gcc llvm; do
  mkdir -p "$WORK/rpms-$L"
  wget -q -nc -e robots=off -P "$WORK/rpms-$L" -i "$WORK/$L.urls" || true
  say "$L wanted=$(wc -l < "$WORK/$L.urls") downloaded=$(find "$WORK/rpms-$L" -name '*.rpm' | wc -l) bytes=$(du -sb "$WORK/rpms-$L" | cut -f1)"
done
for L in gcc llvm; do
  w=$(wc -l < "$WORK/$L.urls"); d=$(find "$WORK/rpms-$L" -name '*.rpm' | wc -l)
  [ "$d" -ge $(( w * 98 / 100 )) ] || stop "$L downloaded $d of $w RPMs (below 98%)"
done

say "### C. compare (image scope) $(date -u +%T)"
OUT=$WORK/report; [ -e "$OUT" ] && stop "$OUT already exists"
python3 "$SKILL/scripts/tizen_compat.py" --baseline "$WORK/rpms-gcc" --candidate "$WORK/rpms-llvm" --rpm-mode payload --mode static --output "$OUT" > "$WORK/compare.private.console" 2>&1
say "compare_exit=$? end=$(date -u +%T)"
[ -f "$OUT/run-summary.json" ] || stop "no run-summary.json (see compare.private.console)"

say "### D. results (counts only)"
sed -n 1,10p "$OUT/summary.md"
python3 - "$OUT" <<'PY'
import json,csv,collections,sys
o=sys.argv[1];d=json.load(open(o+'/run-summary.json'));r=d.get('review') or {};a=d.get('artifact_integrity') or {};t=d.get('test_scope') or {}
print({k:d.get(k) for k in ('objective_completion','execution_status','compatibility_status','coverage_status','ci_gate_status','review_gate')})
print('findings',d.get('finding_counts'))
print('review',r.get('status'),'groups',r.get('groups_required'),'symbols',r.get('required'),'pending_by_kind',{k:v.get('pending') for k,v in (r.get('by_kind') or {}).items()})
print('test_scope objects',t.get('objects'),'findings',t.get('findings'))
s=d.get('statistics') or {};print('export_coverage_percent',(s.get('baseline') or {}).get('export_coverage_percent'),(s.get('candidate') or {}).get('export_coverage_percent'))
print('integrity_failed',sum(1 for v in a.values() if isinstance(v,dict) and v.get('crc_ok') is False),'of',len(a))
csv.field_size_limit(1<<30);c=collections.Counter()
for x in csv.DictReader(open(o+'/findings.csv',newline='')):
    if x['status']=='INCOMPATIBLE': c[x['reason_code']]+=1
print('incompatible_by_reason',dict(c.most_common()))
res=d.get('resource') or {}
for k,v in ((res.get('totals') or {}).get('runtime') or {}).items():
    print('resource_runtime',k,{x:v.get(x) for x in ('baseline','candidate','paired_delta','added_bytes','removed_bytes')})
for k,v in (res.get('package_totals') or {}).items():
    print('package_total',k,{x:v.get(x) for x in ('baseline','candidate','paired_delta','added_bytes','removed_bytes')})
cr=d.get('compiler_runtime_summary') or {}
print('compiler_runtime',{k:(v.get('baseline_objects'),v.get('candidate_objects')) for k,v in (cr.get('families') or {}).items()},'mixed',cr.get('mixed'))
PY
say "report_html=$OUT/index.html"
say "END OF IMAGE PAIR CHECK"
