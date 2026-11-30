#!/usr/bin/env bash
# VD-1 measurement kit (revision 9). FOR CLINESR ONLY. Measurement only, not acceptance.
#
# Usage, from the ClineSR workspace root:
#   bash .local-work/vd1_measure.sh check
#   BASE=<baseline rpm dir> CAND=<candidate rpm dir> bash .local-work/vd1_measure.sh prepare
#   bash .local-work/vd1_measure.sh run <WORK>
#   bash .local-work/vd1_measure.sh summary <WORK>
#   bash .local-work/vd1_measure.sh rerun <WORK> <40-hex commit on origin/main>   (revision 5)
#   bash .local-work/vd1_measure.sh detail <WORK> <7-hex tag>                     (revision 5)
#   Revision 6: summary skips tags not run in this WORK; detail adds object-shape and
#   extraction-error breakdowns and more fixed readelf diagnostic classes.
#   Revision 7: reads v1.5.3-rc1 reports (gzip manifests/evidence, symbol references in findings,
#   reason-code-based classification, owner-review and copy-relocation counts).
#   Revision 9: streams RC3 compact reports and manifests, with name-free distributions.
#
# Revision 5 adds 'rerun' (same sample, another published tool commit) and 'detail'
# (name-free breakdowns of one report). Existing WORK directories from revision 4.2 remain valid.
#
# Guarantees:
#   - Writes only under <workspace>/.local-work/, verified physically (symlinks resolved and rejected).
#   - Never modifies, moves or deletes RPM repositories. It only reads them and copies a sample.
#   - Never commits, pushes, pulls, merges or changes any branch. It only reads Git objects
#     already fetched into the workspace clone.
#   - Sets TMPDIR/TMP/TEMP to <workspace>/.local-work/tmp for itself and all children.
#   - Prints counts only: no package names, file paths from inside RPMs, or symbol names.
#     Raw diagnostics go to WORK/prepare.private.log and the run-*.private.stderr files, which stay local.
# Every failure prints a line starting with "STOP:" and exits non-zero.
set -euo pipefail
umask 077
export LC_ALL=C
export PYTHONDONTWRITEBYTECODE=1

V151=2d43c58b8753c53f58fae906cc4c821bd6227397
FIX=323e0e1b416494a94eac40182970612b6b96d987
SAMPLE_MAX=${SAMPLE_MAX:-150}          # package names per side
SAMPLE_MAX_GB=${SAMPLE_MAX_GB:-5}      # RPM bytes copied per side
MIN_FREE_GB=${MIN_FREE_GB:-30}

stop() { echo "STOP: $*" >&2; exit 1; }
WS=$(git rev-parse --show-toplevel 2>/dev/null) || stop "run this from inside the workspace Git clone"
WS=$(cd -P "$WS" && pwd -P) || stop "cannot resolve workspace"
url=$(git -C "$WS" config --get remote.origin.url | tr "[:upper:]" "[:lower:]")
case "$url" in
  *lhmax2010/image-compatibilty-skill*) ;;
  *) stop "workspace origin is not lhmax2010/Image-Compatibilty-Skill" ;;
esac
LW="$WS/.local-work"
[ -L "$LW" ] && stop ".local-work must be a real directory, not a symlink"
mkdir -p "$LW"
[ -L "$LW" ] && stop ".local-work must be a real directory, not a symlink"
LW=$(cd -P "$LW" && pwd -P) || stop "cannot resolve .local-work"
case "$LW/" in "$WS"/*) ;; *) stop ".local-work resolves outside the workspace" ;; esac
# All temporary files of this script and of every child (sort, python, the tool) stay here.
[ -L "$LW/tmp" ] && stop ".local-work/tmp must not be a symlink"
mkdir -p "$LW/tmp"
export TMPDIR="$LW/tmp" TMP="$LW/tmp" TEMP="$LW/tmp"

# Physical confinement: the path must resolve (symlinks followed) inside $LW,
# and no component between $LW and the path may be a symlink.
inside_lw() {
  local p=$1 real
  real=$(cd -P "$p" 2>/dev/null && pwd -P) || return 1
  case "$real/" in "$LW"/*) ;; *) return 1 ;; esac
  [ "$p" = "$real" ]
}

need_work() {
  [ -n "${1:-}" ] || stop "give the WORK directory printed by 'prepare'"
  inside_lw "$1" || stop "WORK must be a real directory inside $LW (no symlinks)"
  W=$(cd -P "$1" && pwd -P)
  for d in base cand; do
    [ -d "$W/$d" ] && [ ! -L "$W/$d" ] || stop "WORK/$d missing or a symlink"
  done
}

cmd_check() {
  for t in python3 rpm rpm2cpio readelf git tar sha256sum; do
    command -v "$t" >/dev/null || stop "missing tool: $t"
  done
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' || stop "Python 3.10+ required"
  for c in $V151 $FIX; do
    git -C "$WS" cat-file -e "$c^{commit}" 2>/dev/null || stop "commit $c not fetched; run: git -C \"$WS\" fetch origin main"
  done
  free=$(df -Pk "$LW" | awk 'NR==2{print int($4/1048576)}')
  [ "$free" -ge "$MIN_FREE_GB" ] || stop "only ${free} GB free in workspace filesystem (need ${MIN_FREE_GB})"
  echo "python: $(python3 --version 2>&1)  readelf: $(readelf --version | head -1)"
  echo "rpm: $(rpm --version)  free_gb: $free"
  echo "CHECK OK"
}

cmd_prepare() {
  cmd_check >/dev/null
  [ -n "${BASE:-}" ] && [ -d "$BASE" ] && [ -r "$BASE" ] || stop "set BASE to the readable baseline RPM directory"
  [ -n "${CAND:-}" ] && [ -d "$CAND" ] && [ -r "$CAND" ] || stop "set CAND to the readable candidate RPM directory"
  W="$LW/vd1r4-$(date -u +%Y%m%dT%H%M%SZ)"
  [ -e "$W" ] && stop "$W already exists; wait one second and retry"
  mkdir "$W" "$W/base" "$W/cand"
  inside_lw "$W" || stop "new WORK resolves outside $LW"
  # Raw diagnostics (may contain RPM file names) stay in this local log; never share it.
  LOG="$W/prepare.private.log"; : > "$LOG"
  for c in $V151 $FIX; do
    mkdir -p "$W/tool-${c:0:7}"
    git -C "$WS" archive "$c" .agents/skills/tizen-image-compatibility 2>>"$LOG" |
      tar -x -C "$W/tool-${c:0:7}" 2>>"$LOG" || stop "could not export tool ${c:0:7} (details in WORK/prepare.private.log)"
  done
  echo "tool versions: $(cat "$W/tool-${V151:0:7}/.agents/skills/tizen-image-compatibility/VERSION") / $(cat "$W/tool-${FIX:0:7}/.agents/skills/tizen-image-compatibility/VERSION")"
  for side in BASE CAND; do
    d=${!side}
    : > "$W/$side.skipped"
    { find "$d" -name '*.rpm' ! -name '*debug*' -type f -print0 2>>"$LOG" || true; } |
      while IFS= read -r -d '' f; do
        if n=$(rpm -qp --qf '%{NAME}' -- "$f" 2>>"$LOG") && sz=$(stat -c %s -- "$f" 2>>"$LOG"); then
          printf '%s\t%s\t%s\n' "$n" "$sz" "$f"
        else
          echo x >> "$W/$side.skipped"
        fi
      done | sort -T "$TMPDIR" -t$'\t' -k1,1 2>>"$LOG" > "$W/$side.map" || stop "header scan failed for $side (details in WORK/prepare.private.log)"
    [ -s "$W/$side.map" ] || stop "no readable RPMs found under $side"
    echo "scanned $side: rpms=$(wc -l < "$W/$side.map") unreadable_skipped=$(wc -l < "$W/$side.skipped") find_errors=$(grep -c '^find:' "$LOG" || true)"
  done
  python3 - "$W" "$SAMPLE_MAX" "$SAMPLE_MAX_GB" 2>>"$LOG" <<'EOF' || stop "sample selection failed (details in WORK/prepare.private.log; do not share it)"
import sys, collections
w, limit, budget = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]) * 1024**3
def load(side):
    m = collections.defaultdict(list)
    for line in open(f'{w}/{side}.map', encoding='utf-8', errors='surrogateescape'):
        name, size, path = line.rstrip('\n').split('\t', 2)
        m[name].append((int(size), path))
    return m
b, c = load('BASE'), load('CAND')
common = sorted(set(b) & set(c))
if len(common) < 100:
    print(f'common_names {len(common)}  minimum_required 100')
    sys.exit(1)
def cost(n): return max(sum(s for s, _ in b[n]), sum(s for s, _ in c[n]))
targeted = [n for n in common if any(k in n.lower() for k in
            ('icu', 'webkit', 'chromium', 'efl', 'stdc++', 'glibc', 'gcc', 'dbus', 'glib', 'ecore', 'elementary'))]
ranked = sorted(common, key=lambda n: -cost(n))
step = max(1, len(ranked) // limit)
stratified = ranked[::step]
chosen, total = [], 0
for n in targeted + stratified:
    if n in chosen or len(chosen) >= limit:
        continue
    if total + cost(n) > budget:
        continue
    chosen.append(n); total += cost(n)
with open(f'{w}/sample.names', 'w') as out:
    out.write('\n'.join(sorted(chosen)) + '\n')
print(f'common_names {len(common)}  sample_names {len(chosen)}  targeted_in_sample {sum(n in chosen for n in targeted)}  sample_bytes_max_side {total}')
if len(chosen) < 50:
    sys.exit('STOP: fewer than 50 packages fit the byte budget; raise SAMPLE_MAX_GB')
EOF
  for pair in BASE:base CAND:cand; do
    side=${pair%%:*}; dst="$W/${pair##*:}"; fails=0
    join -t$'\t' -j1 "$W/sample.names" "$W/$side.map" 2>>"$LOG" | cut -f3 > "$W/$side.copylist" ||
      stop "sample join failed for $side (details in WORK/prepare.private.log)"
    grep -q '^join:' "$LOG" && stop "join reported unsorted input (details in WORK/prepare.private.log)"
    while IFS= read -r f; do
      cp -p -- "$f" "$dst/" 2>>"$LOG" || fails=$((fails+1))
    done < "$W/$side.copylist"
    [ "$fails" -eq 0 ] || stop "$fails RPM copies failed for $side (details in WORK/prepare.private.log; do not share it)"
  done
  local base_count cand_count base_size cand_size
  base_count=$(ls "$W/base" 2>>"$LOG" | wc -l) && cand_count=$(ls "$W/cand" 2>>"$LOG" | wc -l) &&
    base_size=$(du -sh "$W/base" 2>>"$LOG" | cut -f1) && cand_size=$(du -sh "$W/cand" 2>>"$LOG" | cut -f1) ||
    stop "could not count sampled files (details in WORK/prepare.private.log; do not share it)"
  echo "copied: base=$base_count cand=$cand_count  size: base=$base_size cand=$cand_size"
  echo "PREPARE OK WORK=$W"
}

run_tool() {
  local tag=$1 log
    [ -e "$W/report-$tag" ] || [ -L "$W/report-$tag" ] && stop "report-$tag already exists; use a new WORK from 'prepare'"
    for f in run-$tag.stdout run-$tag.stderr run-$tag.private.stdout run-$tag.private.stderr run-$tag.metrics; do
      [ -e "$W/$f" ] || [ -L "$W/$f" ] && stop "$f already exists; use a new WORK from 'prepare'"
    done
    local skill="$W/tool-$tag/.agents/skills/tizen-image-compatibility"
    inside_lw "$skill/scripts" && [ -f "$skill/scripts/tizen_compat.py" ] &&
      [ ! -L "$skill/scripts/tizen_compat.py" ] || stop "tool path is unavailable or outside WORK"
    log=$(mktemp "$W/run-$tag.private.XXXXXXXX.log") || stop "could not create private run log"
    python3 - "$skill" "$W" "$tag" 2>"$log" <<'EOF' || stop "run failed (see private run logs in WORK; do not share them)"
import resource, subprocess, sys, time
skill, w, tag = sys.argv[1:4]
t = time.time()
rc = subprocess.call(['python3', f'{skill}/scripts/tizen_compat.py', '--baseline', f'{w}/base',
                      '--candidate', f'{w}/cand', '--rpm-mode', 'payload', '--mode', 'static',
                      '--output', f'{w}/report-{tag}'],
                     stdout=open(f'{w}/run-{tag}.private.stdout', 'x'), stderr=open(f'{w}/run-{tag}.private.stderr', 'x'))
peak = round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024, 1)
line = f'{tag} exit={rc} wall_seconds={round(time.time() - t, 1)} peak_rss_mb={peak}'
open(f'{w}/run-{tag}.metrics', 'x').write(line + '\n'); print(line)
if rc == 2:
    print('STOP: tool reported an input error (exit 2); see private run log in WORK', flush=True)
    sys.exit(2)
EOF
}

cmd_run() {
  need_work "${1:-}"
  for tag in ${V151:0:7} ${FIX:0:7}; do
    run_tool "$tag"
  done
  echo "RUN OK"
}

cmd_rerun() {
  need_work "${1:-}"
  local c=${2:-} tag
  [[ "$c" =~ ^[0-9a-f]{40}$ ]] || stop "give the full 40-character commit ID"
  git -C "$WS" cat-file -e "$c^{commit}" 2>/dev/null || stop "commit not fetched; run: git -C \"$WS\" fetch origin main"
  git -C "$WS" merge-base --is-ancestor "$c" origin/main 2>/dev/null || stop "commit is not on origin/main"
  tag=${c:0:7}
  [ -e "$W/tool-$tag" ] || [ -L "$W/tool-$tag" ] && stop "tool-$tag already exists in WORK"
  mkdir "$W/tool-$tag"
  LOG=$(mktemp "$W/rerun-$tag.private.XXXXXXXX.log") || stop "could not create private rerun log"
  git -C "$WS" archive "$c" .agents/skills/tizen-image-compatibility 2>>"$LOG" |
    tar -x -C "$W/tool-$tag" 2>>"$LOG" || stop "could not export tool $tag (details in private rerun log)"
  echo "tool version: $(cat "$W/tool-$tag/.agents/skills/tizen-image-compatibility/VERSION")"
  run_tool "$tag"
  echo "RERUN OK TAG=$tag"
}

report_safety() {
cat <<'PYTHON'
import gzip

STATES = set("COMPATIBLE INCOMPATIBLE IDENTICAL UNKNOWN NOT_APPLICABLE NOT_EXECUTED COMPLETE PARTIAL FAILED PASS FAIL PENDING NONE BLOCKED".split())
DIMENSIONS = set("elf abi api headers linking compiler_runtime kernel ipc commands filesystem packages services security runtime hardware network performance".split())
ROLES = {"RUNTIME", "RUNTIME_WITH_DEBUG", "DEBUG_ONLY", "UNKNOWN"}
CLASSES = {"ELF32", "ELF64"}
MACHINES = {"ARM", "AArch64", "Advanced Micro Devices X86-64", "Intel 80386", "RISC-V", "PowerPC", "PowerPC64", "MIPS R3000"}
TYPES = {"NONE", "REL", "EXEC", "DYN", "CORE"}
CXX = set("c cxx_template cxx_other vtable typeinfo typeinfo_name vtt guard thunk".split())
KINDS = set("DT_NEEDED VERSION_NODE VERSIONED_IMPORT UNVERSIONED_IMPORT COPY_RELOCATION CONSUMER_INVENTORY".split())
CHANGES = set("ADDED MISSING MATCHED CHANGED BASELINE_OBSERVED CANDIDATE_OBSERVED".split())
INVENTORY = set("COMMON VERSION_CHANGED BASELINE_ONLY CANDIDATE_ONLY BASELINE_ONLY_OR_UNRESOLVED AMBIGUOUS_MULTIPLE_VERSIONS AMBIGUOUS_IDENTICAL_NEVRA".split())
REASONS = set("""
    none EXPORT_REMOVED EXPORT_NOT_OBSERVED EXPORT_INVENTORY_INCOMPLETE DUPLICATE_DYNSYM_IDENTITY
    VERSION_DEFINITION_REMOVED VERSION_DEFINITION_NOT_OBSERVED DEFAULT_VERSION_LOOKUP_LOST
    DEFAULT_VERSION_CHANGED DEFAULT_SYMBOL_VERSION_CHANGED DT_NEEDED_CHANGED ELF_AVAILABILITY_UNVERIFIED
    EXECUTABLE_NOT_FOUND OBJECT_UNPAIRED LIBRARY_NOT_FOUND_INCOMPLETE_INVENTORY PROVIDER_AMBIGUOUS
    LIBRARY_REMOVED KIND_CHANGED TLS_KIND_CHANGED DATA_SIZE_DECREASED DATA_SIZE_INCREASED
    IFUNC_TRANSITION NOTYPE_ANNOTATION GNU_UNIQUE_DROPPED SYMBOL_BINDING_CHANGED SYMBOL_VISIBILITY_CHANGED
    INSTRUMENTATION_MISMATCH INSTRUMENTATION_SYMBOL DWARF_ABI_CHANGED DWARF_ABI_UNAVAILABLE
    DIMENSION_NOT_EXECUTED COVERAGE_LIMITATION LOADER_ENV_MISSING UNKNOWN_COLLECTION UNKNOWN_SEARCH_ENVIRONMENT
    UNKNOWN_LOADER_ABI UNKNOWN_LOADER_FEATURE UNKNOWN_VERSION_REQUIREMENT UNKNOWN_SYMBOL_SCOPE UNKNOWN_SYMBOL_SEMANTICS
    MISSING_PROVIDER UNRESOLVABLE_PROVIDER MISSING_VERSION MISSING_SYMBOL SYMBOL_TYPE_MISMATCH VERIFIED
    NEEDED_SONAME_UNAVAILABLE VERSION_NODE_UNAVAILABLE VERSIONED_SYMBOL_UNAVAILABLE ALSO_UNSATISFIED_IN_BASELINE
    UNVERSIONED_SYMBOL_NOT_IN_CLOSURE WEAK_REFERENCE_UNSATISFIED VERSION_PROVIDER_UNAVAILABLE
    REQUIREMENT_INVENTORY_INCOMPLETE CONSUMER_INVENTORY_INCOMPLETE TOOL_TIMEOUT OUTPUT_LIMIT TOOL_UNAVAILABLE
    CONTRACT_DIFFERENCE CONTRACT_UNVERIFIED LINKING_STATIC_DIFFERENCE READELF_DIAGNOSTIC DYNSYM_ROWS_INCONSISTENT
    VERSION_RECORDS_INCONSISTENT HEADER_FIELDS_MISSING OBJECT_INCOMPLETE COPY_RELOC_SIZE_CHANGED
    SYMBOL_BINDING_WEAKENED SYMBOL_BINDING_STRENGTHENED DYNAMIC_WEAK_SEMANTICS
    WEAK_CXX_EXPORT_REMOVED_UNREFERENCED WEAK_CXX_EXPORT_REMOVAL_ACCEPTED WEAK_CXX_EXPORT_REMOVAL_REJECTED
    BYTE_IDENTICAL_OBJECT PROVIDER_BYTE_IDENTICAL REQUIREMENT_SATISFIED COVERAGE_UNIT_FAILED DUPLICATE_REQUIRED_CHECK_ID
""".split())

def fixed(value, choices):
    return value if isinstance(value, str) and value in choices else 'OTHER'

def numeric(value):
    return value if type(value) in (int, float) else None

def counts(values, choices):
    result = {}
    for key, value in (values or {}).items():
        if type(value) is int:
            label = fixed(key, choices)
            result[label] = result.get(label, 0) + value
    return result

def reason(row):
    return fixed(row.get('reason_code') or 'none', REASONS)

def state(row):
    return fixed(row.get('status'), STATES)

def dimension(row):
    return fixed(row.get('dimension'), DIMENSIONS)

import collections
import csv
import json
import os
import re

C = collections.Counter
JSON_STRUCTURE = re.compile(r'["{}\[\]]')
STRING_STRUCTURE = re.compile(r'["\\]')
CHUNK = 256 * 1024
MAX_RECORD = 64 * 1024 * 1024
csv.field_size_limit(MAX_RECORD)


class ReportReader:
    """Stream selected JSON members without retaining skipped inventories."""

    def __init__(self, stream):
        self.stream = stream
        self.buffer = ''
        self.pos = 0
        self.eof = False
        self.decoder = json.JSONDecoder()

    def refill(self,size=CHUNK):
        tail = self.buffer[self.pos:]
        self.pos = 0
        if len(tail) >= MAX_RECORD:
            raise ValueError('report record exceeds decoder limit')
        block = self.stream.read(min(size, MAX_RECORD-len(tail)))
        self.eof = not block
        self.buffer = tail + block

    def peek(self):
        while True:
            while self.pos < len(self.buffer):
                char = self.buffer[self.pos]
                if char not in ' \t\n\r':
                    return char
                self.pos += 1
            if self.eof:
                return ''
            self.refill()

    def take(self, expected):
        if self.peek() != expected:
            raise ValueError('unexpected report JSON separator')
        self.pos += 1

    def value(self):
        self.peek()
        size = CHUNK
        while True:
            try:
                value, end = self.decoder.raw_decode(self.buffer, self.pos)
            except json.JSONDecodeError:
                if self.eof:
                    raise
            else:
                suffix = self.buffer[end:end+1]
                partial_number = type(value) in (int,float) and suffix in ('.','e','E')
                if (suffix and not partial_number) or self.eof:
                    self.pos = end
                    return value
            self.refill(size)
            size = min(size*2,16*1024*1024)

    def token(self, pattern):
        while not self.eof or self.pos < len(self.buffer):
            match = pattern.search(self.buffer, self.pos)
            if match:
                self.pos = match.end()
                return match[0]
            self.pos = len(self.buffer)
            self.refill()
        raise ValueError('unterminated skipped report JSON value')

    def skip_string(self):
        while self.token(STRING_STRUCTURE) != '"':
            if self.pos == len(self.buffer):
                self.refill()
            if self.pos == len(self.buffer):
                raise ValueError('unterminated JSON escape')
            self.pos += 1

    def skip(self):
        char = self.peek()
        if char == '"':
            self.pos += 1
            self.skip_string()
            return
        if char not in ('{','['):
            self.value()
            return
        closing = {'{':'}', '[':']'}
        pending = [closing[char]]
        self.pos += 1
        while pending:
            char = self.token(JSON_STRUCTURE)
            if char == '"':
                self.skip_string()
            elif char in closing:
                if len(pending) >= 128:
                    raise ValueError('report JSON nesting limit exceeded')
                pending.append(closing[char])
            elif char != pending.pop():
                raise ValueError('unbalanced skipped report JSON value')

    def array(self, handler):
        count = 0
        self.take('[')
        if self.peek() != ']':
            while True:
                if handler is None:
                    self.skip()
                else:
                    handler(self.value())
                count += 1
                if self.peek() != ',':
                    break
                self.pos += 1
        self.take(']')
        return count

    def scan(self, fields, arrays):
        branches = {p[:i] for p in (*fields, *arrays) for i in range(1, len(p))}
        selected = {}

        def walk(prefix):
            self.take('{')
            if self.peek() != '}':
                while True:
                    key = self.value()
                    if not isinstance(key, str):
                        raise ValueError('invalid report JSON key')
                    self.take(':')
                    path = (*prefix,key)
                    if path in fields:
                        selected[path] = self.value()
                    elif path in arrays:
                        selected[path] = self.array(arrays[path])
                    elif path in branches and self.peek() == '{':
                        walk(path)
                    else:
                        self.skip()
                    if self.peek() != ',':
                        break
                    self.pos += 1
            self.take('}')

        walk(())
        if self.peek():
            raise ValueError('trailing report JSON data')
        return selected


def scan_json(path, fields=(), arrays=None):
    reader = gzip.open if path.endswith('.gz') else open
    with reader(path,'rt',encoding='utf-8') as stream:
        return ReportReader(stream).scan(set(fields), arrays or {})


def mapping(value):
    return value if isinstance(value,dict) else {}


def number_map(value, names):
    data = mapping(value)
    return {name:numeric(data.get(name)) for name in names}


def manifest_path(root, side, files=None):
    allowed = tuple(f'{side}-manifest.json{ext}' for ext in ('.gz',''))
    hint = mapping(files).get(side)
    # The report may only name one of its two standard manifest files.
    names = ([hint] if hint in allowed else []) + [n for n in allowed if n != hint]
    return next((os.path.join(root,name) for name in names if os.path.isfile(os.path.join(root,name))),None)


def read_manifest(root, side, manifest_files, handler):
    path = manifest_path(root, side, manifest_files)
    if path is None:
        return None
    return scan_json(path, fields={('repository','counts')}, arrays={('elf_objects',):handler})


def requirement_counts(metadata):
    req = mapping(metadata.get(('repository','requirements')))
    by_kind = mapping(req.get('by_kind'))
    return {kind:number_map(by_kind[kind],('failed','satisfied','unknown')) for kind in sorted(by_kind) if kind in KINDS}


def path_owner(row, names):
    owner = row.get('id')
    for item in mapping(row.get('owned_interfaces')).get('elf', []):
        if isinstance(item.get('path'),str) and isinstance(owner,str):
            names[item['path']].add(owner)


def base(name):
    return name.split('@',1)[0] if isinstance(name,str) else ''


def symbol_name(value):
    if not isinstance(value,dict):
        return None
    ref = value.get('$symbol')
    if isinstance(ref,list) and len(ref)==2 and isinstance(ref[1],str):
        return ref[1]
    return value.get('name')


def kind(f):
    interface = f.get('interface')
    i = interface if isinstance(interface,str) else ''
    b, c = f.get('baseline'), f.get('candidate')
    rc = reason(f)
    if rc == 'BYTE_IDENTICAL_OBJECT': return 'BYTE_IDENTICAL_OBJECT'
    if i.startswith('version definition:'): return 'VERSION_DEFINITION'
    if i.endswith(':default lookup') or rc == 'DEFAULT_VERSION_LOOKUP_LOST': return 'DEFAULT_LOOKUP'
    if i.endswith(':default symbol version'): return 'DEFAULT_SYMBOL_VERSION'
    if rc in ('EXPORT_REMOVED', 'EXPORT_NOT_OBSERVED', 'WEAK_CXX_EXPORT_REMOVED_UNREFERENCED',
              'WEAK_CXX_EXPORT_REMOVAL_ACCEPTED', 'WEAK_CXX_EXPORT_REMOVAL_REJECTED') or f.get('removal_context'):
        return 'EXPORT_REMOVED'
    if c is None and isinstance(b,dict) and i == symbol_name(b): return 'EXPORT_REMOVED'
    if b is None and isinstance(c,dict) and i == symbol_name(c): return 'EXPORT_ADDED'
    field = i.rsplit(':',1)[-1] if ':' in i else ''
    if field in ('type','binding','visibility','size') and not isinstance(b,dict): return 'FIELD_'+field.upper()
    if i in ('ELF availability', 'dynamic export collection coverage', 'dynamic export applicability',
             'dynamic interface surface', 'collection coverage', 'DWARF type/layout ABI',
             'duplicate dynamic symbol identities'):
        return 'META:' + i
    return 'OTHER'


ELF_FIELDS = {
    'FIELD_TYPE': {'NOTYPE','OBJECT','FUNC','SECTION','FILE','COMMON','TLS','IFUNC','GNU_IFUNC'},
    'FIELD_BINDING': {'LOCAL','GLOBAL','WEAK','UNIQUE','GNU_UNIQUE'},
    'FIELD_VISIBILITY': {'DEFAULT','INTERNAL','HIDDEN','PROTECTED'},
}


def elf_field(field, value):
    return fixed(value, ELF_FIELDS[field])


def cxx(name):
    if not name.startswith('_Z'): return 'c'
    for prefix, label in (('_ZTV','vtable'),('_ZTI','typeinfo'),('_ZTS','typeinfo_name'),('_ZTT','vtt'),
                          ('_ZGV','guard'),('_ZTh','thunk'),('_ZTv','thunk'),('_ZTc','thunk')):
        if name.startswith(prefix): return label
    return 'cxx_template' if 'I' in name[2:] and 'E' in name else 'cxx_other'


class FindingStats:
    def __init__(self, detail):
        self.detail = detail
        self.by_state = C()
        self.by_reason = C()
        self.incompatible = C()
        self.by_dimension_status = C()
        self.unknown = C()
        self.abi = C()
        self.fields = collections.defaultdict(C)
        self.removed = C()
        self.removed_types = C()
        self.removed_classes = C()
        self.removed_versioned = 0
        self.imported = {side:C() for side in ('baseline','candidate')}
        self.lookup_importers = {side:collections.defaultdict(C) for side in self.imported}
        self.object_counts = {code:C() for code in ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST')}
        self.missing_components = C()
        self.owners = collections.defaultdict(set)
        self.repository_owners = collections.defaultdict(set)
        self.text_refs = 0
        self.max_text_ref = -1

    def finding(self, row):
        d, s, r = dimension(row), state(row), reason(row)
        if row.get('reason_code'):
            self.by_reason[r] += 1
        self.by_state[s,r] += 1
        if s == 'INCOMPATIBLE':
            self.incompatible[d,r] += 1
        if 'text_ref' in row:
            ref = row['text_ref']
            if type(ref) is not int or ref < 0:
                raise ValueError('invalid report text reference')
            self.text_refs += 1
            self.max_text_ref = max(self.max_text_ref,ref)
        if d == 'abi' and r in self.object_counts:
            component = row.get('component')
            if isinstance(component,str) and component:
                self.object_counts[r][component] += 1
            else:
                self.missing_components[r] += 1
        if not self.detail:
            return
        self.by_dimension_status[f'{d}/{s}'] += 1
        if s == 'UNKNOWN':
            self.unknown[f'{d}/{r}'] += 1
        if d != 'abi':
            return
        category = kind(row)
        self.abi[f'{category}/{s}/{r}'] += 1
        b, c = row.get('baseline'), row.get('candidate')
        if category == 'FIELD_SIZE':
            if numeric(b) is None or numeric(c) is None:
                label = 'other'
            else:
                label = 'decrease' if c < b else 'increase' if c > b else 'same'
            self.fields[category][f'{label}/{s}'] += 1
        elif category in ELF_FIELDS:
            self.fields[category][f'{elf_field(category,b)}->{elf_field(category,c)}'] += 1
        elif category == 'EXPORT_REMOVED':
            ctx = mapping(row.get('removal_context'))
            sym = mapping(b)
            name = symbol_name(b) or row.get('interface') or ''
            if not isinstance(name,str):
                name = ''
            binding = elf_field('FIELD_BINDING',ctx.get('binding',sym.get('binding')))
            typ = elf_field('FIELD_TYPE',ctx.get('type',sym.get('type')))
            self.removed[f'{s}/{r}'] += 1
            self.removed_types[f'{binding}/{typ}'] += 1
            self.removed_versioned += bool(ctx.get('versioned', '@' in (name or '')))
            self.removed_classes[fixed(ctx.get('cxx_class') or cxx(base(name)),CXX)] += 1
            observed = mapping(ctx.get('observed_importers'))
            for side in self.imported:
                count = numeric(observed.get(side))
                if count is None and base(name):
                    self.lookup_importers[side][base(name)][binding] += 1
                elif count:
                    self.imported[side][binding] += 1

    def pair(self, row):
        component, owner = row.get('component'), row.get('baseline_package_id')
        if isinstance(component,str) and isinstance(owner,str):
            self.repository_owners[component].add(owner)

    def package(self, row):
        path_owner(row,self.owners)

    def importers(self, side, obj):
        target = self.lookup_importers[side]
        if target:
            for symbol in obj.get('imports') or ():
                bind = target.pop(base(symbol.get('base_name') or symbol.get('name')),None)
                if bind:
                    self.imported[side].update(bind)

    def print_targets(self):
        for code, objects in self.object_counts.items():
            distribution = C(objects.values())
            owner_sets = [self.repository_owners.get(obj) or self.owners.get(obj,()) for obj in objects]
            owners = {owner for group in owner_sets if len(group)==1 for owner in group}
            print('finding_concentration', code, 'findings', objects.total()+self.missing_components[code],
                  'distinct_objects', len(objects), 'missing_object_rows', self.missing_components[code],
                  'distinct_packages', len(owners), 'unattributed_objects', sum(not group for group in owner_sets),
                  'ambiguous_package_objects', sum(len(group)>1 for group in owner_sets),
                  'findings_per_object_top_10', sorted(distribution.items(),reverse=True)[:10])


def read_results(root, stats):
    if not os.path.isfile(os.path.join(root,'results.json')):
        return {}
    fields = {(name,) for name in ('status','summary','manifest_files','coverage_details_file','review')}
    fields |= {('quality_gate','status')}
    fields |= {('repository',name) for name in ('inventory_states','comparison_validity','instrumentation_downgrades','requirements')}
    fields |= {('repository','symbol_differences','by_role')}
    values = scan_json(os.path.join(root,'results.json'), fields, {
        ('findings',):stats.finding, ('repository','elf_pairs'):stats.pair, ('package_results',):stats.package,
        ('texts',):None, ('report_values',):None, ('repository','confounders'):None,
    })
    if ('findings',) not in values:
        raise ValueError('report findings array missing')
    if stats.max_text_ref >= values.get(('texts',),0):
        raise ValueError('report text reference out of range')
    return values


def print_coverage(root, metadata, stats, *, detail=False):
    print('  compact_tables', 'texts', metadata.get(('texts',),0),
          'values', metadata.get(('report_values',),0), 'findings_with_text_ref', stats.text_refs)
    leaf = metadata.get(('coverage_details_file',))
    if leaf is None:
        return
    path = os.path.join(root,'coverage-details.json.gz')
    if leaf != 'coverage-details.json.gz' or not os.path.isfile(path):
        raise ValueError('report coverage sidecar missing or unsupported')
    if detail:
        counts = scan_json(path, arrays={(dimension,):None for dimension in DIMENSIONS})
        print('  coverage_sidecar_units', {key[0]:count for key,count in sorted(counts.items())})
    print('  coverage_sidecar_bytes', os.path.getsize(path))


def print_review(root, metadata):
    rv = mapping(metadata.get(('review',)))
    runfile = os.path.join(root,'run-summary.json')
    if not rv and os.path.isfile(runfile):
        rv = mapping(scan_json(runfile, fields={('review',)}).get(('review',)))
    if rv:
        print('review', number_map(rv,('required','accepted','rejected','pending','unmatched','groups_required','groups_pending'))
              | {'status': fixed(rv.get('status'), {'NONE','PENDING','COMPLETE'})})
    group_file = os.path.join(root, 'weak-export-review.csv')
    detail_file = os.path.join(root, 'weak-export-review-details.csv')
    group_sizes, legacy_groups, classes = C(), C(), C()
    demangled = 0
    if os.path.isfile(group_file):
        with open(group_file,newline='',encoding='utf-8',errors='replace') as stream:
            rows = csv.DictReader(stream)
            if 'symbols' in (rows.fieldnames or ()):
                for row in rows:
                    value = row.get('symbols') or ''
                    if not re.fullmatch(r'[1-9][0-9]{0,11}', value):
                        raise ValueError('invalid review group size')
                    group_sizes[int(value)] += 1
            else:
                for row in rows:
                    classes[fixed(row.get('cxx_class'), CXX)] += 1
                    demangled += bool(row.get('demangled'))
                    obj = row.get('soname') or row.get('path')
                    if obj:
                        legacy_groups[row.get('package'),obj] += 1
                group_sizes.update(legacy_groups.values())
    if os.path.isfile(detail_file):
        with open(detail_file,newline='',encoding='utf-8',errors='replace') as stream:
            for row in csv.DictReader(stream):
                classes[fixed(row.get('cxx_class'), CXX)] += 1
                demangled += bool(row.get('demangled'))
    if os.path.isfile(group_file):
        print('review_groups', group_sizes.total(), 'symbols_in_groups',
              sum(size*groups for size,groups in group_sizes.items()),
              'symbols_per_group_distribution', sorted(group_sizes.items()))
    if classes or os.path.isfile(detail_file):
        print('weak_review_rows', classes.total(), 'by_cxx_class', dict(classes.most_common(10)),
              'demangled_filled', demangled)
PYTHON
}

cmd_summary() {
  need_work "${1:-}"
  local log
  log=$(mktemp "$W/summary.private.XXXXXXXX.log") || stop "could not create private summary log"
  shift
  local t; for t in "$@"; do [[ "$t" =~ ^[0-9a-f]{7}$ ]] || stop "tags must be 7 hex characters"; done
  python3 -c "$(report_safety)
$(cat <<'EOF'
import sys
w, *tags = sys.argv[1:]
tags = list(dict.fromkeys(tags))
def size(p):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs)
print('VD-1 RESULT (revision 9, counts only)')
print('sample: base_rpms', len(os.listdir(f'{w}/base')), 'cand_rpms', len(os.listdir(f'{w}/cand')),
      'base_bytes', size(f'{w}/base'), 'cand_bytes', size(f'{w}/cand'))
for tag in tags:
    r = f'{w}/report-{tag}'
    if not os.path.isfile(f'{w}/run-{tag}.metrics'):
        print('===', tag, 'not run in this WORK'); continue
    metrics = open(f'{w}/run-{tag}.metrics').read().strip()
    if not re.fullmatch(rf'{tag} exit=-?\d+ wall_seconds=\d+\.\d+ peak_rss_mb=\d+\.\d+', metrics):
        sys.exit('invalid metrics record')
    print(f'=== {tag}', metrics, 'report_bytes', size(r))
    stats = FindingStats(detail=False)
    res = read_results(r,stats)
    if not res:
        stderr = f'{w}/run-{tag}.private.stderr'
        if not os.path.isfile(stderr):
            stderr = f'{w}/run-{tag}.stderr'
        if os.path.isfile(stderr):
            with open(stderr, errors='replace') as diagnostics:
                print('no results.json; stderr_lines', sum(1 for _ in diagnostics))
        else:
            print('no results.json; stderr unavailable')
        continue
    for side in ('baseline', 'candidate'):
        metrics_counts = collections.defaultdict(C)
        asan = [0]
        def collect(obj):
            for field, choices in (('machine',MACHINES),('class',CLASSES),('elf_runtime_role',ROLES),('export_inventory_status',STATES)):
                metrics_counts[field][fixed(obj.get(field),choices)] += 1
            if obj.get('export_inventory_status') == 'UNKNOWN':
                code = obj.get('export_inventory_reason_code')
                label = fixed(code,REASONS) if code else 'limit' if 'limit' in str(obj.get('error','')) else 'other'
                metrics_counts['incomplete'][label] += 1
            asan[0] += any(isinstance(name,str) and 'asan' in name for name in obj.get('needed') or ())
        m = read_manifest(r,side,res.get(('manifest_files',)),collect)
        if m is None:
            print(f'## {side} manifest unavailable')
            continue
        c = mapping(m.get(('repository','counts')))
        print(f'## {side}', 'rpm_total', numeric(c.get('rpm_total')), 'metadata_complete', numeric(c.get('metadata_complete')),
              'extracted', numeric(c.get('extracted')), 'extraction_failed', numeric(c.get('extraction_failed')))
        print('  elf_objects', m.get(('elf_objects',)), 'elf_complete', numeric(c.get('elf_complete')),
              'export_inventories_complete', numeric(c.get('export_inventories_complete')))
        for label, key in (('machines','machine'),('classes','class'),('roles','elf_runtime_role'),
                           ('export_status','export_inventory_status'),('incomplete_reason_codes','incomplete')):
            print('  '+label, dict(metrics_counts[key]))
        print('  asan_objects',asan[0],'exports_total',numeric(c.get('exports')),'imports_total',numeric(c.get('imports')))
    head = mapping(res.get(('summary',)))
    print('## result status', fixed(res.get(('status',)),STATES), 'gate', fixed(res.get(('quality_gate','status')),STATES),
          'findings', res[('findings',)])
    print('  by_status', counts(head.get('by_status'), STATES))
    print('  inventory_states', counts(res.get(('repository','inventory_states')), INVENTORY))
    print('  comparison_validity', fixed(res.get(('repository','comparison_validity')), {'COMPARABLE','CONFOUNDED'}),
          'confounder_count', res.get(('repository','confounders'),0))
    print('  instrumentation_downgrades', counts(res.get(('repository','instrumentation_downgrades')), REASONS))
    req = mapping(res.get(('repository','requirements')))
    print('  requirements_by_kind', requirement_counts(res))
    print('  requirements_by_reason', counts(req.get('by_reason'), REASONS))
    print('  symbol_differences_by_role', {k: counts(v.get('by_change'), CHANGES)
          for k,v in mapping(res.get(('repository','symbol_differences','by_role'))).items() if k in {'EXPORT','IMPORT'}})
    print('  reason_codes', dict(stats.by_reason.most_common(20)))
    print('  incompatible_by_dimension_reason', {f'{a}/{b}': n for (a,b),n in stats.incompatible.most_common(15)})
    print('  linking_incompatible_by_reason', {b:n for (a,b),n in stats.incompatible.items() if a=='linking'})
    stats.print_targets()
    print_review(r,res)
    print_coverage(r,res,stats)
    run_path = f'{r}/run-summary.json'
    if os.path.isfile(run_path):
        keys = ('requested_objective','objective_completion','execution_status','compatibility_status','coverage_status','ci_gate_status')
        run = scan_json(run_path,fields={(key,) for key in keys})
        print('  run_summary', {key:fixed(run.get((key,)),STATES | {'EXPORT_SYMBOLS','PACKAGE_INVENTORY','STATIC_REPORT'})
              for key in keys})
print('END OF VD-1 RESULT')
EOF
)" "$W" "${V151:0:7}" "${FIX:0:7}" "$@" 2>"$log" || stop "summary failed (see private summary log in WORK; do not share it)"
}

cmd_detail() {
  need_work "${1:-}"
  local tag=${2:-} log
  [[ "$tag" =~ ^[0-9a-f]{7}$ ]] || stop "tag must be 7 hex characters"
  [ -d "$W/report-$tag" ] && [ ! -L "$W/report-$tag" ] || stop "report-$tag missing; run 'run' or 'rerun' first"
  log=$(mktemp "$W/detail.private.XXXXXXXX.log") || stop "could not create private detail log"
  python3 -c "$(report_safety)
$(cat <<'EOF'
import sys
w, tag = sys.argv[1:]
r = f'{w}/report-{tag}'
C = collections.Counter
def top(counter, n=15):
    return dict(counter.most_common(n))
print(f'VD-1 DETAIL (revision 9, tag {tag}, counts only)')
# Full repositories, from the header scan made by 'prepare' (no names printed).
maps = {}
for side in ('BASE', 'CAND'):
    names, total, rows = set(), 0, 0
    for line in open(f'{w}/{side}.map', encoding='utf-8', errors='surrogateescape'):
        name, size, _ = line.rstrip('\n').split('\t', 2)
        names.add(name); total += int(size); rows += 1
    maps[side] = names
    print(f'full_{side.lower()}: rpms {rows} bytes {total} names {len(names)}')
print('full_common_names', len(maps['BASE'] & maps['CAND']),
      'base_only_names', len(maps['BASE'] - maps['CAND']), 'cand_only_names', len(maps['CAND'] - maps['BASE']))
metrics = open(f'{w}/run-{tag}.metrics').read().strip()
if not re.fullmatch(rf'{tag} exit=-?\d+ wall_seconds=\d+\.\d+ peak_rss_mb=\d+\.\d+', metrics):
    sys.exit('invalid metrics record')
print(metrics)
# Report size by top-level entry; entry names are tool outputs, checked against an allowlist pattern.
known_entries = {
    '.compat-run', 'baseline-manifest.json', 'candidate-manifest.json', 'collection.log',
    'baseline-manifest.json.gz', 'candidate-manifest.json.gz', 'weak-export-review.csv',
    'expected-tests.json', 'expected-tests-results.json', 'build/',
    'elf-symbol-summary.csv', 'evidence/', 'extraction-errors.csv', 'findings.csv',
    'index.html', 'linking-details.csv', 'package-symbol-summary.csv', 'packages.csv',
    'requirement-findings.csv', 'results.json', 'rpm-repository.json', 'run-summary.json',
    'summary.md', 'symbol-differences.csv', 'test-results.csv', 'coverage-details.json.gz',
    'weak-export-review-details.csv',
}
sizes = C()
for entry in os.scandir(r):
    if entry.is_dir(follow_symlinks=False):
        b = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(entry.path) for f in fs)
        key = entry.name + '/'
    else:
        b, key = entry.stat(follow_symlinks=False).st_size, entry.name
    sizes[key if key in known_entries else 'other'] += b
print('report_bytes_by_entry', top(sizes, 15))
stats = FindingStats(detail=True)
res = read_results(r,stats)
if not res:
    sys.exit('report results unavailable')
print('findings', res[('findings',)], 'by_dimension_status', top(stats.by_dimension_status,20))
print('unknown_by_dimension_reason', top(stats.unknown,20))
print('abi_by_kind_status_reason', top(stats.abi,25))
for field, pairs in sorted(stats.fields.items()):
    print(f'  {field.lower()}_pairs', top(pairs,12))
print_coverage(r,res,stats,detail=True)
stats.print_targets()
print('linking_incompatible_by_reason', {b:n for (a,b),n in stats.incompatible.items() if a=='linking'})
print('requirements_by_kind', requirement_counts(res))
print_review(r,res)
# Export inventory incompleteness: name-free flags plus sanitized readelf diagnostic signatures.
def signature(line):
    # Emit a fixed template. Masking tokens cannot reliably identify short names.
    level = 'Warning' if line.lstrip().startswith('Warning:') else 'Error'
    for pattern, label in (
        (r'local symbol.*sh_info|sh_info value', 'local symbol beyond dynsym sh_info'),
        (r'program interpreter', 'interpreter unavailable'),
        (r'version (?:index|information|symbol|definition|need)', 'version metadata diagnostic'),
        (r'(?:dynamic|symbol) table', 'symbol table diagnostic'),
        (r'section (?:header|name|size|offset)', 'section metadata diagnostic'),
        (r'(?:corrupt|invalid|truncat|extends past|out of range)', 'invalid or truncated ELF data'),
        (r'(?:NOBITS|has no data|not dumped|no data)', 'section without file data'),
        (r'(?:debuglink|debugaltlink|gnu_debug|separate debug)', 'debug link diagnostic'),
        (r'(?:DWARF|debug_|\.debug)', 'debug info diagnostic'),
        (r'(?:dynamic segment|PT_DYNAMIC|\.dynamic)', 'dynamic segment diagnostic'),
        (r'(?:reloc)', 'relocation diagnostic'),
        (r'(?:string table|strtab)', 'string table diagnostic'),
        (r'(?:\bnote\b|\.note)', 'note diagnostic'),
        (r'(?:unable to|could not|cannot|failed to|short read)', 'read failure'),
        (r'(?:unknown|unrecogni|unsupported|unhandled)', 'unsupported feature'),
    ):
        if re.search(pattern, line, re.IGNORECASE):
            return f'{level}: {label}'
    return f'{level}: other readelf diagnostic'
def path_class(p):
    p = p or ''
    if p.startswith('/usr/lib/debug/') or '/.debug/' in p: return 'debug_tree'
    if p.endswith('.debug'): return 'debug_suffix'
    if re.search(r'\.ko(\.[a-z]+)?$', p): return 'kernel_module'
    if p.endswith('.o') or p.endswith('.a'): return 'object_or_archive'
    if re.search(r'\.so(\.[0-9.]+)?$', p): return 'shared_library_name'
    if '/bin/' in p or '/sbin/' in p or '/libexec/' in p: return 'executable_dir'
    return 'other'
def elf_type(obj):
    return fixed(str(obj.get('type') or '').split(' ', 1)[0], TYPES)
def ident(o):
    return (o.get('package_path') or o.get('path'), o.get('build_id'), o.get('size'))
class ManifestStats:
    def __init__(self, side):
        self.side = side
        self.total = self.without_build = self.reloc_objects = self.reloc_entries = self.bad = 0
        self.identities, self.bad_identities = C(), C()
        self.role_type, self.path_class, self.shape = C(), C(), C()
        self.flags, self.sigs = C(), C()
        self.unflagged = C()

    def collect(self,o):
        self.total += 1
        relocs = o.get('copy_relocations') or ()
        self.reloc_objects += bool(relocs)
        self.reloc_entries += len(relocs)
        identity = ident(o) if o.get('build_id') else None
        if identity:
            self.identities[identity] += 1
        else:
            self.without_build += 1
        stats.importers(self.side,o)
        role = fixed(o.get('elf_runtime_role'),ROLES)
        typ = elf_type(o)
        pc = path_class(o.get('package_path') or o.get('path'))
        self.role_type[f'{role}/{typ}'] += 1
        self.path_class[pc] += 1
        if o.get('export_inventory_status') != 'UNKNOWN':
            return
        self.bad += 1
        if identity:
            self.bad_identities[identity] += 1
        exp = 'exports' if o.get('exports') else 'no_exports'
        self.shape[f"{role}/{typ}/{pc}/{exp}/{fixed(o.get('export_inventory_reason_code'),REASONS)}"] += 1
        flags, sigs = self.flags, self.sigs
        defs = {v.get('name') for v in o.get('version_definitions') or []}
        reqs = {v.get('name') for v in o.get('version_requirements') or []}
        f = set()
        if not o.get('complete'): f.add('object_incomplete')
        if not all(o.get(k) for k in ('class', 'endianness', 'type')): f.add('header_field_missing')
        if any(s.get('version') and s['version'] not in defs for s in o.get('exports') or []): f.add('export_version_undefined')
        if any(s.get('version') and s['version'] not in reqs for s in o.get('imports') or []): f.add('import_version_unrequired')
        if any(s.get('version') and s.get('version_index') is not None and not s.get('version_file') for s in o.get('imports') or []):
            f.add('import_version_file_missing')
        if o.get('export_inventory_reason_code'): f.add('code:' + fixed(o['export_inventory_reason_code'], REASONS))
        dups = set(o.get('duplicate_dynsym_identities') or [])
        if dups:
            norm = lambda n: re.sub(r'(?<=\S) \(\d+\)$', '', n or '')
            ex = C(norm(x.get('name')) for x in o.get('exports') or [])
            im = C(norm(x.get('name')) for x in o.get('imports') or [])
            src = set()
            for d in dups:
                src.add('export+export' if ex[d] > 1 else 'import+import' if im[d] > 1 else 'export+import' if ex[d] and im[d] else 'unmatched')
            for x in src: f.add('duplicates_' + x)
            dex = [x for x in o.get('exports') or [] if norm(x.get('name')) in dups]
            for x in {f"dup_export_{fixed(x.get('binding'), {'GLOBAL','WEAK','UNIQUE','GNU_UNIQUE'})}_{fixed(x.get('type'), {'FUNC','OBJECT','NOTYPE','TLS','IFUNC','GNU_IFUNC','COMMON'})}_{'versioned' if '@' in (x.get('name') or '') else 'unversioned'}" for x in dex}:
                f.add(x)
            f.add('duplicate_names_' + ('1' if len(dups) == 1 else '2-9' if len(dups) < 10 else '10-99' if len(dups) < 100 else '100+'))
        warned = False
        for ref in o.get('export_inventory_evidence') or []:
            if not re.fullmatch(r'evidence/[a-f0-9]{64}\.txt(\.gz)?', ref):
                continue
            p = os.path.join(r, ref)
            if not os.path.isfile(p) and os.path.isfile(p + '.gz'):
                p += '.gz'
            if os.path.commonpath((os.path.realpath(p), os.path.realpath(r))) != os.path.realpath(r):
                continue
            if not os.path.isfile(p) or os.path.getsize(p) > 1024 * 1024:
                continue
            reader = gzip.open if p.endswith('.gz') else open
            with reader(p, 'rb') as evidence:
                preview = evidence.read(1024 * 1024 + 1)
            if len(preview) > 1024 * 1024:
                continue
            for line in preview.decode('utf-8', 'replace').splitlines():
                diagnostic = re.match(r'^\S*readelf\S*: ((?:Warning|Error):.*)', line)
                if diagnostic:
                    warned = True; sigs[signature(diagnostic[1])] += 1
        if warned: f.add('readelf_diagnostic')
        flags.update(f)
        if not f:
            self.unflagged[identity] += 1

    def describe(self, other):
        side = self.side
        print(f'identical_build_id_and_size_{side}', sum(count for key,count in self.identities.items() if key in other.identities),
              'of', self.total, 'without_build_id', self.without_build)
        print(f'copy_relocations_{side}', 'objects',self.reloc_objects,'entries',self.reloc_entries)
        print(f'objects_{side}', self.total, 'by_role_type', top(self.role_type,10), 'by_path_class', top(self.path_class,10))
        print(f'  export_incomplete_{side}_shape', top(self.shape,12))
        identical = sum(count for key,count in self.bad_identities.items() if key in other.identities)
        if identical:
            self.flags['identical_on_other_side'] = identical
        unflagged = sum(count for key,count in self.unflagged.items() if not key or key not in other.identities)
        if unflagged:
            self.flags['no_flag'] = unflagged
        print(f'export_incomplete_{side}', self.bad, 'flags', dict(self.flags))
        if self.sigs:
            print(f'  readelf_signatures_{side}', top(self.sigs,8))

manifests = {side:ManifestStats(side) for side in ('baseline','candidate')}
for side, source in manifests.items():
    if read_manifest(r,side,res.get(('manifest_files',)),source.collect) is None:
        print('manifest_unavailable',side)
print('removed_exports', stats.removed.total(), 'by_status_reason',top(stats.removed,10))
print('  by_binding_type',top(stats.removed_types,12))
print('  versioned', stats.removed_versioned,'by_cxx_class',top(stats.removed_classes,10))
print('  imported_by_some_baseline_object', stats.imported['baseline'].total(),'by_binding',dict(stats.imported['baseline']),
      'imported_by_some_candidate_object',stats.imported['candidate'].total())
print('reason_by_status',top(C({f'{s}/{r}':n for (s,r),n in stats.by_state.items() if s!='COMPATIBLE'}),25))
print('compatible_reasons',top(C({r:n for (s,r),n in stats.by_state.items() if s=='COMPATIBLE'}),10))
for side,other in (('baseline','candidate'),('candidate','baseline')):
    manifests[side].describe(manifests[other])
ee = f'{r}/extraction-errors.csv'
if os.path.isfile(ee):
    errors = C()
    with open(ee,newline='',encoding='utf-8',errors='replace') as stream:
        for x in csv.DictReader(stream):
            side = fixed(x.get('side'),{'baseline','candidate'})
            stage = fixed(x.get('stage'),{'metadata','extraction','payload','elf','identity'})
            code = fixed(x.get('reason_code'),REASONS) if x.get('reason_code') else 'NONE'
            tool = fixed(os.path.basename(x.get('tool') or '') or 'none',{'rpm','rpm2cpio','readelf','llvm-readelf','cpio','none'})
            errors[f'{side}/{stage}/{code}/{tool}'] += 1
    print('extraction_errors',errors.total(),'by_side_stage_code_tool',top(errors,12))
print('END OF VD-1 DETAIL')
EOF
)" "$W" "$tag" 2>"$log" || stop "detail failed (see private detail log in WORK; do not share it)"
}

case "${1:-}" in
  check) cmd_check ;;
  prepare) cmd_prepare ;;
  run) cmd_run "${2:-}" ;;
  summary) shift; cmd_summary "$@" ;;
  rerun) cmd_rerun "${2:-}" "${3:-}" ;;
  detail) cmd_detail "${2:-}" "${3:-}" ;;
  *) stop "usage: $0 check | prepare | run <WORK> | summary <WORK> [tag...] | rerun <WORK> <commit> | detail <WORK> <tag>" ;;
esac
