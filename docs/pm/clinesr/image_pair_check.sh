#!/usr/bin/env bash
# image_pair_check.sh: find the binary RPM repositories of two builds, download them,
# and compare them with the Tizen Image Compatibility Skill (static, payload mode).
# Read-only towards the repository server. Writes only under WORK. Never runs target binaries.
# Usage: image_pair_check.sh SKILL_DIR WORK BASE_BUILD_URL CAND_BUILD_URL PRODUCTS_ROOT_URL SHARED_BASE_REPO_URL
# All URLs end with '/'. Output: WORK/RESULT.txt (counts only). Exit 0 = report produced, 4 = stopped (reason in RESULT.txt).
set -u
SKILL=$1; WORK=$2; BURL=$3; CURL=$4; ROOT=$5; SHARED=$6
mkdir -p "$WORK" || exit 4
WORK=$(readlink -f "$WORK"); RES=$WORK/RESULT.txt
export TMPDIR=$WORK/tmp; mkdir -p "$TMPDIR"
exec > >(tee "$RES") 2>&1
say(){ echo "$*"; }
stop(){ say "STOP: $*"; say "END OF IMAGE PAIR CHECK"; exit 4; }
dirs(){ curl -fsS --max-time 120 "$1" 2>/dev/null | grep -o 'href="[^"?/.][^"?]*/"' | cut -d'"' -f2; }
nrpm(){ curl -fsS --max-time 120 "$1" 2>/dev/null | grep -o 'href="[^"?/]*\.rpm"' | grep -vcE 'debug(info|source)'; }
mask(){ sed -E 's#//[^/@]*@#//***@#'; }
bname(){ basename "${1%/}"; }
say "IMAGE PAIR CHECK v1 $(date -u +%FT%TZ)"
say "tool: $(cat "$SKILL/VERSION" 2>/dev/null || echo missing)"
[ -f "$SKILL/scripts/tizen_compat.py" ] || stop "tool not found"
BN=$(bname "$BURL"); CN=$(bname "$CURL")

# A0. discovery record (names, shapes and counts only), useful when no repository is found
say "### A0. discovery"
say "-- official/current branches"; dirs "${ROOT}official/current/" | head -40
for b in $(dirs "${ROOT}official/current/" | grep -i kant); do for r in $(dirs "${ROOT}official/current/$b"); do
  l=$(dirs "${ROOT}official/current/$b$r"); say "$b$r subdirs=$(echo "$l" | grep -c .) latest=$(echo "$l" | grep -cx 'latest/') base_build=$(echo "$l" | grep -cx "$BN/") cand_build=$(echo "$l" | grep -cx "$CN/") sample=$(echo "$l" | grep -vx 'latest/' | head -2 | tr '\n' ' ')"
done; done
say "-- candidate build folder"; curl -fsS --max-time 120 "$CURL" 2>/dev/null | grep -o 'href="[^"?/.][^"?]*"' | cut -d'"' -f2 | head -20
say "-- candidate parent folder"; curl -fsS --max-time 120 "$(dirname "${CURL%/}")/" 2>/dev/null | grep -o 'href="[^"?/.][^"?]*"' | cut -d'"' -f2 | head -20
for side in base cand; do u=$BURL; [ $side = cand ] && u=$CURL
  x=$(curl -fsS --max-time 120 "${u}builddata/snapshotinfo/" 2>/dev/null | grep -o 'href="[^"?/]*\.xml"' | cut -d'"' -f2 | head -1)
  [ -n "$x" ] || { say "snapshotinfo_$side=absent"; continue; }
  curl -fsS --max-time 300 -o "$WORK/snapshot-$side.private.xml" "${u}builddata/snapshotinfo/$x" || { say "snapshotinfo_$side=download_failed"; continue; }
  f=$WORK/snapshot-$side.private.xml; say "-- snapshotinfo_$side bytes=$(wc -c < "$f")"
  for t in SnapshotInfo PackageDirectory Installed rpm; do grep -m1 -oE "<$t[^>]*>[^<]{0,200}" "$f" | sed -E 's/"[^"]*"/"V"/g; s/>[^<]+$/>TEXT/'; done
  grep -oE '"[^"]*/[^"]*"|>[^<]*/[^<]*<' "$f" | tr -d '"<>' | sed -E 's#^/##' | cut -d/ -f1-4 | sort | uniq -c | awk '$1>=20' | sort -rn | head -8
done

# A. locate binary RPM repositories. A repo dir is good when <dir>armv7l/ or <dir>noarch/ holds non-debug RPMs.
probe(){ # $1 = packages dir URL; prints "armv7l_count noarch_count"
  echo "$(nrpm "${1}armv7l/") $(nrpm "${1}noarch/")"; }
locate(){ # $1 = build URL, $2 = build name; prints the first good packages dir URL
  local cands=("${1}repos/product/armv7l/packages/" "${1}repos/product/packages/")
  local b r
  for b in $(dirs "${ROOT}official/current/" | grep -i kant); do
    for r in $(dirs "${ROOT}official/current/$b"); do
      if dirs "${ROOT}official/current/$b$r" | grep -qx "$2/"; then
        cands+=("${ROOT}official/current/$b$r$2/repos/product/armv7l/packages/" "${ROOT}official/current/$b$r$2/repos/product/packages/")
      fi
    done
  done
  local c p
  for c in "${cands[@]}"; do
    p=$(probe "$c"); echo "  tried $(echo "$c" | mask) -> armv7l=${p% *} noarch=${p#* }" >&2
    [ "${p% *}" -gt 0 ] 2>/dev/null && { echo "$c"; return 0; }
  done
  return 1; }
say "### A. locate binary repositories"
say "-- baseline $BN"; BREPO=$(locate "$BURL" "$BN") || BREPO=
say "-- candidate $CN"; CREPO=$(locate "$CURL" "$CN") || CREPO=
say "baseline_repo=$( [ -n "$BREPO" ] && echo "$BREPO" | mask || echo NOT_FOUND)"
say "candidate_repo=$( [ -n "$CREPO" ] && echo "$CREPO" | mask || echo NOT_FOUND)"
SP=$(probe "$SHARED"); say "shared_base_repo armv7l=${SP% *} noarch=${SP#* }"
[ -n "$BREPO" ] && [ -n "$CREPO" ] || stop "BINARY_REPO_NOT_FOUND (baseline=${BREPO:+found} candidate=${CREPO:+found})"

# B. download (non-debug RPMs only), shared base repo once, hard-linked into both sides
FREE=$(df -BG --output=avail "$WORK" | tail -1 | tr -dc 0-9); say "free_gb=$FREE"
[ "$FREE" -ge "${MIN_FREE_GB:-45}" ] || stop "less than ${MIN_FREE_GB:-45} GB free"
get(){ # $1 = packages dir URL, $2 = target dir
  local a; mkdir -p "$2"
  for a in armv7l noarch; do
    wget -q -e robots=off -r -l1 -np -nd -A '*.rpm' -R '*-debuginfo-*,*-debugsource-*' -P "$2" "${1}$a/" || true
  done
  find "$2" -maxdepth 1 -type f ! -name '*.rpm' -delete; }
say "### B. download $(date -u +%T)"
get "$BREPO" "$WORK/rpms-base"; get "$CREPO" "$WORK/rpms-cand"; get "$SHARED" "$WORK/rpms-shared"
for s in base cand shared; do say "rpms_$s=$(find "$WORK/rpms-$s" -name '*.rpm' | wc -l) bytes_$s=$(du -sb "$WORK/rpms-$s" | cut -f1)"; done
for s in base cand; do mkdir -p "$WORK/in-$s"; cp -al "$WORK/rpms-$s/." "$WORK/in-$s/"; cp -aln "$WORK/rpms-shared/." "$WORK/in-$s/" 2>/dev/null || true; say "input_$s=$(find "$WORK/in-$s" -name '*.rpm' | wc -l)"; done
[ "$(find "$WORK/in-base" -name '*.rpm' | wc -l)" -gt 0 ] && [ "$(find "$WORK/in-cand" -name '*.rpm' | wc -l)" -gt 0 ] || stop "download produced no RPMs"

# C. compare
say "### C. compare $(date -u +%T)"
OUT=$WORK/report; [ -e "$OUT" ] && stop "$OUT already exists"
python3 "$SKILL/scripts/tizen_compat.py" --baseline "$WORK/in-base" --candidate "$WORK/in-cand" --rpm-mode payload --mode static --output "$OUT" > "$WORK/compare.private.console" 2>&1
say "compare_exit=$? end=$(date -u +%T)"
[ -f "$OUT/run-summary.json" ] || stop "no run-summary.json (see compare.private.console)"

# D. results (counts only)
say "### D. results"
sed -n 1,10p "$OUT/summary.md"
python3 - "$OUT" <<'PY'
import json,csv,collections,sys
o=sys.argv[1];d=json.load(open(o+'/run-summary.json'));r=d.get('review') or {};s=d.get('statistics') or {};a=d.get('artifact_integrity') or {};t=d.get('test_scope') or {}
print({k:d.get(k) for k in ('objective_completion','execution_status','compatibility_status','coverage_status','ci_gate_status','review_gate')})
print('findings',d.get('finding_counts'))
print('review',r.get('status'),'groups',r.get('groups_required'),'symbols',r.get('required'),'pending_by_kind',{k:v.get('pending') for k,v in (r.get('by_kind') or {}).items()})
print('test_scope objects',t.get('objects'),'findings',t.get('findings'))
print('export_coverage_percent',(s.get('baseline') or {}).get('export_coverage_percent'),(s.get('candidate') or {}).get('export_coverage_percent'))
print('integrity_failed',sum(1 for v in a.values() if isinstance(v,dict) and v.get('crc_ok') is False),'of',len(a))
csv.field_size_limit(1<<30);c=collections.Counter();u=collections.Counter()
for x in csv.DictReader(open(o+'/findings.csv',newline='')):
    if x['status']=='INCOMPATIBLE': c[x['reason_code']]+=1
print('incompatible_by_reason',dict(c.most_common()))
PY
say "report_html=$OUT/index.html"
say "END OF IMAGE PAIR CHECK"
