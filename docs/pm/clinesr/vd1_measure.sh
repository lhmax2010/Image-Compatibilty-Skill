#!/usr/bin/env bash
# VD-1 measurement kit (revision 15). FOR CLINESR ONLY. Measurement only, not acceptance.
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
#   Revision 9: reads aggregate receipts and streams findings, manifests and legacy reports.
#   Revision 10: checks gzip CRCs and keeps unaffected sections readable.
#   Revision 11: counts test scope, export review kinds and informational inventory diagnostics.
#   Revision 12: diagnoses the RC5 import-duplicate exception from saved report evidence.
#   Revision 13: counts recorded import-duplicate exceptions and local relocation anchors.
#   Revision 14: counts nameless LOCAL UND placeholders and affected objects.
#   Revision 15: reports static resource, extended RPM and compiler-runtime counts.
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
  for t in python3 rpm rpm2cpio readelf git tar sha256sum gzip; do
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
import hashlib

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
    WEAK_DEPENDENCY_CHANGED SCRIPTLET_CHANGED TRIGGER_CHANGED MIXED_CXX_RUNTIME MIXED_UNWINDER
    SYMBOL_BINDING_WEAKENED SYMBOL_BINDING_STRENGTHENED DYNAMIC_WEAK_SEMANTICS
    WEAK_CXX_EXPORT_REMOVED_UNREFERENCED WEAK_CXX_EXPORT_REMOVAL_ACCEPTED WEAK_CXX_EXPORT_REMOVAL_REJECTED
    TEST_BINARY_SCOPE UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED EXECUTABLE_EXPORT_REMOVED_UNREFERENCED
    UNIQUE_CXX_EXPORT_REMOVAL_ACCEPTED UNIQUE_CXX_EXPORT_REMOVAL_REJECTED
    EXECUTABLE_EXPORT_REMOVAL_ACCEPTED EXECUTABLE_EXPORT_REMOVAL_REJECTED UNCLASSIFIED
    ARTIFACT_INTEGRITY_FAILED BYTE_IDENTICAL_OBJECT PROVIDER_BYTE_IDENTICAL REQUIREMENT_SATISFIED COVERAGE_UNIT_FAILED DUPLICATE_REQUIRED_CHECK_ID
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
import subprocess
import sys
import traceback
import zlib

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


READ_ERRORS = (OSError, EOFError, ValueError, zlib.error, csv.Error, KeyError, TypeError, AttributeError)
GZIP_KINDS = ('baseline_manifest','candidate_manifest','coverage_details','evidence','other')


def section(kind, load, default=None):
    try:
        return load()
    except READ_ERRORS as exc:
        print('unreadable',kind,type(exc).__name__)
        traceback.print_exc(file=sys.stderr)
        return default


def gzip_kind(root,path):
    relative = os.path.relpath(path,root)
    return {'baseline-manifest.json.gz':'baseline_manifest',
            'candidate-manifest.json.gz':'candidate_manifest',
            'coverage-details.json.gz':'coverage_details'}.get(
                relative,'evidence' if relative.startswith('evidence/') else 'other')


def gzip_integrity(root):
    """Ask GNU gzip to validate every member, batching successful files."""
    def test(paths):
        return subprocess.run(['gzip','-t','--',*paths],stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL,check=False).returncode == 0

    def diagnose(path):
        try:
            with gzip.open(path,'rb') as stream:
                while stream.read(1024*1024):
                    pass
        except READ_ERRORS as exc:
            return type(exc).__name__
        return 'CalledProcessError'

    checked = {kind:dict(passed=0,failed=0) for kind in GZIP_KINDS}
    failed = set()
    labels = set()

    def batch(paths):
        valid = test(paths)
        for path in paths:
            kind = gzip_kind(root,path)
            passed = valid or (len(paths)>1 and test([path]))
            checked[kind]['passed' if passed else 'failed'] += 1
            if not passed:
                failed.add(path)
                labels.add((kind,diagnose(path)))

    def walk_error(exc):
        raise exc

    paths = []
    for directory,_,files in os.walk(root,followlinks=False,onerror=walk_error):
        for leaf in files:
            path = os.path.join(directory,leaf)
            if not leaf.endswith('.gz') or os.path.islink(path):
                continue
            paths.append(path)
            if len(paths)==64:
                batch(paths)
                paths.clear()
    if paths:
        batch(paths)
    print('integrity',checked)
    for kind,error in sorted(labels):
        print('unreadable',kind,error)
    return failed


def mapping(value):
    return value if isinstance(value,dict) else {}


def number_map(value, names):
    data = mapping(value)
    return {name:numeric(data.get(name)) for name in names}


def csv_rows(root, filename):
    path = os.path.join(root,filename)
    if os.path.isfile(path):
        with open(path,newline='',encoding='utf-8') as stream:
            yield from csv.DictReader(stream)


def read_manifest(root, side, files, handler, failed):
    allowed = (f'{side}-manifest.json.gz', f'{side}-manifest.json')
    hint = mapping(files).get(side)
    names = ([hint] if hint in allowed else []) + [n for n in allowed if n != hint]
    for leaf in names:
        path = os.path.join(root,leaf)
        if os.path.isfile(path):
            if path in failed:
                return None
            return scan_json(path, fields={('repository','counts')}, arrays={('elf_objects',):handler})
    return None


SIDES = ('baseline','candidate')
SIDE_STATS = set("""
    rpm_total metadata_complete extracted extraction_failed payload_unscanned installed_rpm_count
    elf_observed elf_collected elf_complete export_objects_applicable export_inventories_complete
    exports imports payload_coverage_percent export_coverage_percent export_unique_symbol_names
    export_lookup_identities import_unique_symbol_names import_lookup_identities static_objects
""".split())
SUMMARY_STATES = {
    'requested_objective': {'EXPORT_SYMBOLS','PACKAGE_INVENTORY','STATIC_REPORT'},
    'scope': {'RPM_REPOSITORY_PAYLOAD','RPM_REPOSITORY_METADATA','RUNTIME_ROOTFS'},
    **dict.fromkeys(('objective_completion','execution_status','compatibility_status','coverage_status',
                    'ci_gate_status','review_gate'),STATES),
}
SUMMARY_FIELDS = (*SUMMARY_STATES, 'statistics','finding_counts','errors','linking_summary',
                  'linking_detail_counts','export_incomplete_by_reason','removed_exports','review',
                  'identical_objects','identical_objects_with_incomplete_inventory','coverage_duplicate_check_ids',
                  'coverage_unit_failures','missing_reason_codes','test_scope','informational_inventory_diagnostics',
                  'local_anchor_rows','local_placeholder_rows','local_placeholder_objects',
                  'resource','resource_gate','package_field_changes','compiler_runtime_summary')


def run_summary(root):
    path = os.path.join(root,'run-summary.json')
    if os.path.isfile(path):
        fields = {(k,) for k in SUMMARY_FIELDS if k != 'statistics'}
        fields |= {('statistics',k) for k in (*SIDES,'requirements')}
        values = scan_json(path, fields)
        summary = {p[-1]:v for p,v in values.items() if len(p)==1}
        summary['statistics'] = {p[-1]:v for p,v in values.items() if len(p)==2}
        return summary
    # Old WORK directories predate the aggregate handoff.
    values = legacy_results(root)
    summary = {'statistics':{s:values.get(('repository',s),{}) for s in SIDES}}
    summary['statistics']['requirements'] = values.get(('repository','requirements'),{})
    summary['finding_counts'] = mapping(values.get(('summary',))).get('by_status',{})
    summary['compatibility_status'] = values.get(('status',))
    summary['ci_gate_status'] = values.get(('quality_gate','status'))
    for key in ('removed_exports','linking_summary','review','export_incomplete_by_reason'):
        summary[key] = values.get((key,),{})
    return summary


def legacy_results(root):
    path = os.path.join(root,'results.json')
    if not os.path.isfile(path):
        return {}
    fields = {(k,) for k in ('summary','status','linking_summary','review','removed_exports',
                             'export_incomplete_by_reason')}
    fields |= {('quality_gate','status'), *(('repository',side) for side in SIDES),
               ('repository','requirements')}
    return scan_json(path,fields)


def requirement_counts(summary):
    req = mapping(mapping(summary.get('statistics')).get('requirements'))
    by_kind = mapping(req.get('by_kind'))
    return {kind:number_map(by_kind[kind],('failed','satisfied','unknown')) for kind in sorted(by_kind) if kind in KINDS}


BINDINGS = {'GLOBAL','WEAK','UNIQUE','GNU_UNIQUE'}
SYMBOL_TYPES = {'UNKNOWN','NOTYPE','OBJECT','FUNC','SECTION','FILE','COMMON','TLS','IFUNC','GNU_IFUNC'}
COLLECTORS = {'readelf','rpm','rpm2cpio','nm','abidiff','clang','pkg-config'}
EXCEPTIONS = {'ValueError','RuntimeError','TypeError','KeyError','OSError','IndexError','AttributeError',
              'MemoryError','TimeoutError','AssertionError','OverflowError'}
TARGET_REASONS = ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST')
POLICY_REASONS = ('TEST_BINARY_SCOPE','UNIQUE_CXX_EXPORT_REMOVED_UNREFERENCED','EXECUTABLE_EXPORT_REMOVED_UNREFERENCED')
REVIEW_KINDS = {'WEAK_CXX','UNIQUE_CXX','EXECUTABLE_EXPORT'}
IMPORT_DUPLICATE_DIAGNOSTICS = {'IMPORT_DUPLICATE_ENTRIES','DYNSYM_SH_INFO_LOCAL'}
INFORMATIONAL_INVENTORY = IMPORT_DUPLICATE_DIAGNOSTICS | {'DYNSYM_LOCAL_ANCHOR_ROWS','DYNSYM_LOCAL_PLACEHOLDER_ROWS'}


def print_summary(summary):
    stats = mapping(summary.get('statistics'))
    print('run_summary', {k:fixed(summary.get(k),labels) for k,labels in SUMMARY_STATES.items() if k in summary})
    for side in SIDES:
        data = mapping(stats.get(side))
        print(f'## {side}', {k:numeric(v) for k,v in sorted(data.items()) if k in SIDE_STATS})
        if data.get('export_incomplete_by_reason'):
            print('  export_incomplete_by_reason', counts(data['export_incomplete_by_reason'],REASONS))
    print('finding_counts',counts(summary.get('finding_counts'),STATES))
    print('requirements_by_kind',requirement_counts(summary))
    print('requirements_by_reason',counts(mapping(stats.get('requirements')).get('by_reason'),REASONS))
    removed = mapping(summary.get('removed_exports'))
    print('removed_exports',number_map(removed,('findings','versioned')))
    for label, allowed in (('by_reason',REASONS),('by_binding',BINDINGS|{'LOCAL','UNKNOWN'}),
                           ('by_type',SYMBOL_TYPES),('by_cxx_class',CXX)):
        print('  removed_'+label,counts(removed.get(label),allowed))
    print_policy(summary)
    print('identity_and_coverage',number_map(summary,('identical_objects','identical_objects_with_incomplete_inventory',
                                                   'coverage_duplicate_check_ids','missing_reason_codes')))
    print('coverage_unit_failures',counts(summary.get('coverage_unit_failures'),EXCEPTIONS))
    error_totals = C()
    for receipt in summary.get('errors') or ():
        side = fixed(receipt.get('side'),set(SIDES))
        collector = fixed(receipt.get('collector'),COLLECTORS)
        n = numeric(receipt.get('error_count'))
        error_totals[f'{side}/{collector}'] += n if n is not None else 1
    print('errors_by_collector',dict(sorted(error_totals.items())))
    linking = collections.defaultdict(C)
    for reason_code, values in mapping(summary.get('linking_summary')).items():
        for key,v in number_map(values,('count','check_count')).items():
            if v is not None:
                linking[fixed(reason_code,REASONS)][key] += v
    print('linking_summary', {key:dict(value) for key,value in sorted(linking.items())})
    details = mapping(summary.get('linking_detail_counts'))
    print('linking_detail_counts', {key:counts(details.get(key),choices) for key,choices in
          (('by_status',STATES),('by_state',REASONS),('by_kind',KINDS | {'version','import','needed'})) if key in details})


def print_policy(summary):
    review = mapping(summary.get('review'))
    if review:
        print('review',number_map(review,('required','accepted','rejected','pending','unmatched','groups_required','groups_pending'))
              | {'status':fixed(review.get('status'),{'NONE','PENDING','COMPLETE'})})
        by_kind = {kind:number_map(value,('required','pending','accepted','rejected'))
                   for kind,value in mapping(review.get('by_kind')).items() if kind in REVIEW_KINDS}
        if by_kind:
            print('review_by_kind',by_kind)
    test_scope = mapping(summary.get('test_scope'))
    if test_scope:
        print('test_scope',number_map(test_scope,('objects','findings'))
              | {'by_original_reason':counts(test_scope.get('by_original_reason'),REASONS)})
    inventory = mapping(summary.get('informational_inventory_diagnostics'))
    if inventory:
        print('informational_inventory_diagnostics',
              {side:counts(inventory.get(side),INFORMATIONAL_INVENTORY) for side in SIDES})
    if 'local_anchor_rows' in summary:
        print('local_anchor_rows',number_map(mapping(summary['local_anchor_rows']),SIDES))
    for field in ('local_placeholder_rows','local_placeholder_objects'):
        values = mapping(summary.get(field))
        print(field,number_map(values,SIDES) if values else 'not recorded')
    resources = mapping(summary.get('resource'))
    runtime_totals = mapping(mapping(resources.get('totals')).get('runtime'))
    measures = ('file_bytes','load_file_bytes','load_mem_bytes','section_total_bytes',
                'text','rodata','data','bss','eh','dynlink','debug','symtab','other')
    print('resource_runtime_totals',
          {key:number_map(mapping(runtime_totals[key]),(*SIDES,'delta')) for key in measures if key in runtime_totals}
          if runtime_totals else 'not recorded')
    print('resource_gate',fixed(summary['resource_gate'],{'NOT_CONFIGURED','PASS','FAIL'})
          if 'resource_gate' in summary else 'not recorded')
    print('resource_budget_violations',counts(resources.get('violation_counts'),
          {'object_growth_percent','package_growth_percent','total_growth_percent','load_mem_growth_percent'})
          if resources else 'not recorded')
    packages = mapping(summary.get('package_field_changes'))
    print('package_field_changes',counts(packages.get('by_reason'),
          {'WEAK_DEPENDENCY_CHANGED','SCRIPTLET_CHANGED','TRIGGER_CHANGED'}) if packages else 'not recorded')
    runtime = mapping(summary.get('compiler_runtime_summary'))
    families = ('libgcc_s','libstdcxx','libcxx','libunwind','libatomic','openmp','compiler_rt','sanitizer')
    mixed = ('MIXED_CXX_RUNTIME','MIXED_UNWINDER')
    family_counts = mapping(runtime.get('families'))
    mixed_counts = mapping(runtime.get('mixed'))
    print('compiler_runtime_summary', {
        'families':{key:number_map(mapping(family_counts[key]),('baseline_objects','candidate_objects',
             'baseline_packages','candidate_packages','gained_objects','dropped_objects'))
             for key in families if key in family_counts},
        'transitions':counts(runtime.get('transitions'),{a+'→'+b for a in families for b in families if a!=b}),
        'mixed':{key:number_map(mapping(mixed_counts[key]),(*SIDES,'already_on_baseline'))
                 for key in mixed if key in mixed_counts},
    } if runtime else 'not recorded')


def csv_cell(value):
    if not isinstance(value,str):
        return ''
    return value[1:] if value[:2] in ("'=", "'+", "'-", "'@", "'\t", "'\r") else value


def symbol_value(value):
    if isinstance(value,dict):
        ref = value.get('$symbol')
        return (ref[1] if isinstance(ref,list) and len(ref)==2 else value.get('name')) or ''
    value = csv_cell(value)
    if value.startswith('{'):
        return symbol_value(json.loads(value))
    return value if value not in ('UNKNOWN','None') else ''


def symbol_key(name, version=None, base=None):
    name = re.sub(r'(?<=\S) \(\d+\)$','',name)
    leaf, _, suffix = name.partition('@')
    version = version or suffix.lstrip('@')
    return base or leaf, re.sub(r'(?<=\S) \(\d+\)$','',version) if version else ''


def cxx(name):
    if not name.startswith('_Z'):
        return 'c'
    for prefix, label in (('_ZTV','vtable'),('_ZTI','typeinfo'),('_ZTS','typeinfo_name'),
                          ('_ZGV','guard'),('_ZTh','thunk'),('_ZTv','thunk'),('_ZTc','thunk')):
        if name.startswith(prefix):
            return label
    return 'template' if re.search(r'I.+E',name[2:]) else 'other'


TEST_DIR = re.compile(r'(?:testcase|tests?|unittests?|gtest|usr-ut)')
TEST_SUFFIX = re.compile(r'(?:-ut|_ut|-test|_test|unittests|-tests)$')


def test_path(path):
    segments = path.split('/')
    return any(TEST_DIR.fullmatch(segment) for segment in segments) or bool(TEST_SUFFIX.search(segments[-1]))


def object_kind(obj):
    typ = (obj.get('type') or '').split(' ',1)[0]
    pie = any(flag.startswith('FLAGS_1:') and 'PIE' in flag.split(':',1)[1].split()
              for flag in obj.get('dynamic_flags') or ())
    if typ == 'EXEC' or pie or (typ == 'DYN' and obj.get('interpreter') and not obj.get('soname')):
        return 'executable'
    if typ == 'DYN':
        return 'shared_library'
    return 'other' if typ else 'unknown'


def size_bucket(count):
    if count == 1:
        return '1'
    if count < 10:
        return '2-9'
    if count < 100:
        return '10-99'
    return '100-999' if count < 1000 else '1000+'


class FindingTriage:
    def __init__(self):
        self.findings = 0
        self.by_status = C()
        self.linking = C()
        self.policy_rows = C()
        self.text_refs = 0
        self.target_rows = {}
        self.targets_by_object = collections.defaultdict(set)
        self.objects = {}
        self.owners = collections.defaultdict(set)
        self.providers = {side:{} for side in SIDES}
        self.by_provider = {side:collections.defaultdict(set) for side in SIDES}
        self.imports = {side:{} for side in SIDES}
        self.available = {}

    def finding(self,row):
        self.findings += 1
        s,d,r = state(row),dimension(row),reason(row)
        self.by_status[f'{d}/{s}'] += 1
        self.text_refs += row.get('text_ref') not in (None,'')
        if s == 'INCOMPATIBLE' and d == 'linking':
            self.linking[r] += 1
        if r in POLICY_REASONS:
            self.policy_rows[f'{r}/{s}'] += 1
        original = row.get('scope_original_reason')
        policy_symbol = (r in POLICY_REASONS and (r != 'TEST_BINARY_SCOPE' or original in TARGET_REASONS))
        if d != 'abi' or not (policy_symbol or s == 'INCOMPATIBLE' and r in TARGET_REASONS):
            return
        component = csv_cell(row.get('component'))
        name = symbol_value(row.get('baseline'))
        if not name:
            leaf = csv_cell(row.get('interface'))
            if r == 'EXPORT_REMOVED' or original == 'EXPORT_REMOVED':
                name = leaf
            elif leaf.endswith(':default lookup'):
                name = leaf.removesuffix(':default lookup')
        key = row.get('id') or self.findings
        if key in self.target_rows:
            raise ValueError('duplicate triage Finding ID')
        self.target_rows[key] = (r,component,name,None)
        if component:
            self.targets_by_object[component].add(name)

    def context(self,row):
        key = row.get('id')
        saved = self.target_rows.get(key)
        if saved and row.get('removal_context'):
            self.target_rows[key] = (*saved[:3],row['removal_context'])

    def pair(self,row):
        component = row.get('component')
        if component not in self.targets_by_object:
            return
        owner = row.get('baseline_package_id')
        if owner:
            self.owners[component].add(owner)
        for side in SIDES:
            path = row.get(side+'_object')
            if isinstance(path,str) and path:
                self.providers[side][component] = path

    def read(self,root):
        findings_path = os.path.join(root,'findings.csv')
        results_path = os.path.join(root,'results.json')
        csv_available = os.path.isfile(findings_path)
        def load_csv():
            for row in csv_rows(root,'findings.csv'):
                self.finding(row)
            return True

        if csv_available and not section('findings_csv',load_csv,False):
            self.__init__()
            csv_available = False
        manifest_files = {}
        if os.path.isfile(results_path) and (self.target_rows or not csv_available):
            def record(row):
                if not csv_available:
                    self.finding(row)
                self.context(row)
            # CSV is the authoritative row census. Stream the JSON for
            # original removal checks omitted from the CSV and exact pair IDs.
            data = section('results',lambda:scan_json(results_path,{('manifest_files',)},
                           {('findings',):record,('repository','elf_pairs'):self.pair}))
            if data is not None:
                manifest_files = data.get(('manifest_files',),{})
            elif not csv_available:
                self.__init__()
        elif not csv_available:
            print('unreadable findings FileNotFoundError')
        for row in csv_rows(root,'elf-symbol-summary.csv'):
            component = row.get('component')
            if component not in self.targets_by_object:
                continue
            owner = row.get('baseline_package_id') or row.get('package_id')
            path = row.get('baseline_path')
            if path and path != 'UNKNOWN':
                if owner and owner != 'UNKNOWN' and not self.owners[component]:
                    self.owners[component].add(owner)
                self.objects.setdefault(component,('unknown',path,{}))
        # Legacy rootfs package CSV attaches exact Finding IDs.
        unmatched = {key:row[1] for key,row in self.target_rows.items() if not self.owners.get(row[1])}
        if unmatched:
            for row in csv_rows(root,'packages.csv'):
                owner = row.get('id')
                ids = row.get('finding_ids') or ''
                if owner and ids.startswith('['):
                    for key in json.loads(ids):
                        if key in unmatched:
                            self.owners[unmatched[key]].add(owner)
        for component,names in self.targets_by_object.items():
            for side in SIDES:
                path = self.providers[side].get(component)
                if not path and not component.startswith('/@repository/'):
                    self.providers[side][component] = path = component
                if path:
                    self.by_provider[side][path].add(component)
            for name in names:
                if not name:
                    continue
                key = symbol_key(name)
                for side in SIDES:
                    self.imports[side].setdefault(key,set())
                    if '@@' in name:
                        self.imports[side].setdefault((key[0],''),set())
        return manifest_files

    def inspect(self,side,obj):
        path = obj.get('path')
        if not isinstance(path,str):
            return
        if side == 'baseline':
            components = self.by_provider[side].get(path,())
            for component in components:
                names = self.targets_by_object[component]
                bindings = {s['name']:s.get('binding') for s in obj.get('exports') or () if s.get('name') in names}
                self.objects[component] = (object_kind(obj),obj.get('package_path') or path,bindings)
        if obj.get('elf_runtime_role') == 'DEBUG_ONLY':
            return
        required = self.imports[side]
        for records in (obj.get('imports'),obj.get('copy_relocations')):
            for s in records or ():
                name = s.get('name')
                if not isinstance(name,str):
                    continue
                observed = required.get(symbol_key(name,s.get('version'),s.get('base_name')))
                # Two distinct paths suffice to exclude any single provider.
                if observed is not None and len(observed)<2:
                    observed.add(path)

    def importer_label(self,component,name,context):
        observed = mapping(mapping(context).get('observed_importers'))
        if all(type(observed.get(side)) is int for side in SIDES):
            return 'more' if any(observed[side]>0 for side in SIDES) else '0'
        if not name:
            return 'unknown'
        key = symbol_key(name)
        uncertain = False
        for side in SIDES:
            if not self.available.get(side):
                uncertain = True
                continue
            paths = self.imports[side].get(key,set())
            if '@@' in name:
                paths = paths | self.imports[side].get((key[0],''),set())
            provider = self.providers[side].get(component)
            if len(paths)>1 or (provider and any(path!=provider for path in paths)):
                return 'more'
            uncertain |= bool(paths) and not provider
        return 'unknown' if uncertain else '0'

    def describe(self):
        rows = collections.defaultdict(C)
        objects = collections.defaultdict(C)
        tests = collections.defaultdict(C)
        missing = C()
        for r,component,name,ctx in self.target_rows.values():
            typ,path,bindings = self.objects.get(component,('unknown',component,{}))
            binding = mapping(ctx).get('binding') or bindings.get(name)
            binding = 'UNIQUE' if binding=='GNU_UNIQUE' else fixed(binding,BINDINGS)
            versioned = mapping(ctx).get('versioned')
            version = ('yes' if versioned or '@' in name else 'no') if name or type(versioned) is bool else 'unknown'
            path_flag = 'test' if test_path(path) else 'non_test' if path else 'unknown'
            tests[r][path_flag] += 1
            category = '/'.join((typ,binding,cxx(symbol_key(name)[0]) if name else 'unknown',version,
                                 self.importer_label(component,name,ctx),path_flag))
            rows[r][category] += 1
            if component:
                objects[r][component] += 1
            else:
                missing[r] += 1
        print('policy_triage_by_reason_status',dict(sorted(self.policy_rows.items())))
        for r in (*TARGET_REASONS, *POLICY_REASONS):
            if r in POLICY_REASONS and r not in rows:
                continue
            obj_counts = objects[r]
            histogram = C()
            for n in obj_counts.values():
                histogram[size_bucket(n)] += 1
            owner_sets = [self.owners.get(o,()) for o in obj_counts]
            owners = {owner for group in owner_sets if len(group)==1 for owner in group}
            total = obj_counts.total()+missing[r]
            tops = obj_counts.most_common(50)
            def share(limit):
                count = sum(n for _,n in tops[:limit])
                return {'findings':count,'percent':round(100*count/total,4) if total else None}
            print('incompatible_triage' if r in TARGET_REASONS else 'policy_triage',r,'object_kind/binding/cxx_class/versioned/importers/test_path',dict(sorted(rows[r].items())))
            print('test_path_counts',r,{flag:tests[r][flag] for flag in ('test','non_test','unknown')})
            print('finding_concentration',r,'findings',total,'distinct_objects',len(obj_counts),
                  'distinct_packages',len(owners),'unattributed_objects',sum(not group for group in owner_sets),
                  'ambiguous_package_objects',sum(len(group)>1 for group in owner_sets),'missing_object_rows',missing[r],
                  'findings_per_object_histogram',{b:histogram[b] for b in ('1','2-9','10-99','100-999','1000+')},
                  'top_10',share(10),'top_50',share(50))


def print_review(root):
    group_file = os.path.join(root,'weak-export-review.csv')
    group_sizes, legacy_groups = C(), C()
    if os.path.isfile(group_file):
        with open(group_file,newline='',encoding='utf-8') as stream:
            rows = csv.DictReader(stream)
            if 'symbols' in (rows.fieldnames or ()):
                for row in rows:
                    value = row.get('symbols') or ''
                    if not re.fullmatch(r'[1-9][0-9]{0,11}',value):
                        raise ValueError('invalid review group size')
                    group_sizes[int(value)] += 1
            else:
                for row in rows:
                    obj = row.get('soname') or row.get('path')
                    if obj:
                        legacy_groups[row.get('package'),obj] += 1
                group_sizes.update(legacy_groups.values())
        print('review_groups',group_sizes.total(),'symbols_in_groups',sum(n*v for n,v in group_sizes.items()),
              'symbols_per_group_distribution',sorted(group_sizes.items()))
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
print('VD-1 RESULT (revision 15, counts only)')
print('sample: base_rpms', len(os.listdir(f'{w}/base')), 'cand_rpms', len(os.listdir(f'{w}/cand')),
      'base_bytes', size(f'{w}/base'), 'cand_bytes', size(f'{w}/cand'))
for tag in tags:
    r = f'{w}/report-{tag}'
    if not os.path.isfile(f'{w}/run-{tag}.metrics'):
        print('===', tag, 'not run in this WORK'); continue
    metrics = open(f'{w}/run-{tag}.metrics').read().strip()
    if not re.fullmatch(rf'{tag} exit=-?\d+ wall_seconds=\d+\.\d+ peak_rss_mb=\d+\.\d+', metrics):
        sys.exit('invalid metrics record')
    print(f'=== {tag}', metrics, 'report_bytes', section('report_size',lambda:size(r)))
    section('integrity',lambda:gzip_integrity(r))
    if not any(os.path.isfile(os.path.join(r,name)) for name in ('run-summary.json','results.json')):
        stderr = f'{w}/run-{tag}.private.stderr'
        if not os.path.isfile(stderr):
            stderr = f'{w}/run-{tag}.stderr'
        if os.path.isfile(stderr):
            with open(stderr, errors='replace') as diagnostics:
                print('no report; stderr_lines',sum(1 for _ in diagnostics))
        else:
            print('no report; stderr unavailable')
        continue
    section('run_summary',lambda:print_summary(run_summary(r)))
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
print(f'VD-1 DETAIL (revision 15, tag {tag}, counts only)')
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
    'weak-export-review-details.csv', 'test-scope-objects.csv',
    'resource-summary.csv','resource-objects.csv','resource-packages.csv','resource-partitions.csv','compiler-runtime.csv',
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
failed = section('integrity',lambda:gzip_integrity(r),set())
stats = FindingTriage()
manifest_files = section('findings',lambda:stats.read(r),{})
print('findings',stats.findings,'by_dimension_status',top(stats.by_status,20))
print('linking_incompatible_by_reason',dict(sorted(stats.linking.items())))
def detail_summary():
    summary = run_summary(r)
    print('requirements_by_kind',requirement_counts(summary))
    print_policy(summary)
section('run_summary',detail_summary)
print('findings_with_text_ref',stats.text_refs)
coverage = os.path.join(r,'coverage-details.json.gz')
if os.path.isfile(coverage) and coverage not in failed:
    def coverage_units():
        units = scan_json(coverage,arrays={(dim,):None for dim in DIMENSIONS})
        print('coverage_sidecar_units',{key[0]:count for key,count in sorted(units.items())})
    section('coverage_details',coverage_units)
section('review',lambda:print_review(r))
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


# Match the RC5 predicate exactly. The wider pattern only labels rejected text.
RC5_SH_INFO = re.compile(
    r"(?:[^:\s]*/)?(?:[\w.-]*readelf): Warning: local symbol \d+ found at index >= \.dynsym's sh_info value of \d+"
)
EVIDENCE_REF = re.compile(r'evidence/([a-f0-9]{64})\.txt(?:\.gz)?')
WARNING_WORDS = frozenset((
    'local', 'symbol', 'found', 'at', 'index', '>=', '>', '<=', '<', '=',
    ".dynsym's", ".symtab's", '.dynsym', '.symtab', 'sh_info', 'value', 'of',
    'is', 'in', 'the', 'section', 'header', 'size', 'offset', 'table',
    'version', 'invalid', 'unexpected', 'missing', 'out', 'range',
))


def warning_template(line):
    # Construct the public shape from fixed vocabulary only, even for malformed lines.
    prefix = re.match(r'^\S*readelf\S*:\s*(Warning|Error):\s*', line, re.I)
    level = prefix[1].lower() if prefix else 'unrecognized prefix'
    message = line[prefix.end():] if prefix else line
    words = []
    for word in message.split()[:32]:
        token = word.lower()
        if word.isascii() and word.isdecimal():
            words.append('<n>')
        elif token in WARNING_WORDS:
            words.append(token)
        elif not words or words[-1] != '<text>':
            words.append('<text>')
    return level + ': ' + ' '.join(words)


def evidence_lines(root, ref, failed):
    match = EVIDENCE_REF.fullmatch(ref)
    if not match:
        raise ValueError('invalid evidence reference')
    path = os.path.join(root, ref)
    if not path.endswith('.gz') and not os.path.isfile(path):
        path += '.gz'
    if (os.path.realpath(path) != os.path.join(os.path.realpath(root), 'evidence', os.path.basename(path))
            or os.path.islink(path) or not os.path.isfile(path) or path in failed):
        raise ValueError('unavailable report evidence')
    digest = hashlib.sha256()
    opener = gzip.open if path.endswith('.gz') else open
    with opener(path, 'rb') as stream:
        while raw := stream.readline(CHUNK + 1):
            if len(raw) > CHUNK:
                raise ValueError('evidence line exceeds decoder limit')
            digest.update(raw)
            yield from raw.decode('utf-8', 'replace').splitlines()
    if digest.hexdigest() != match[1]:
        raise ValueError('evidence digest mismatch')


def warning_evidence(root, ref, failed):
    exact, first, rejected = False, None, set()
    for line in evidence_lines(root, ref, failed):
        line = line.strip()
        if not line:
            continue
        if RC5_SH_INFO.fullmatch(line):
            exact = True
            continue
        rejected.add('READELF_TEXT_UNMATCHED' if re.search(r'local\s+symbol|sh_info', line, re.I)
                     else 'OTHER_DIAGNOSTIC')
        if first is None:
            first = warning_template(line)
    return exact, rejected, first


DYNSYM_TABLE = re.compile(r"Symbol table '\.dynsym' contains (\d+) entries:")
DYNSYM_ROW = re.compile(r'^[ \t]*(\d+):[ \t]+[0-9a-fA-F]+[ \t]+(?:0[xX][0-9a-fA-F]+|\d+)'
                        r'[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+)[ \t]+(\S+)(?:[ \t](.*))?$')


def dynsym_row_details(root, ref, failed):
    # A saved marker determines the outcome. This read explains which row checks
    # failed, without retaining symbol rows or printing their contents.
    details, advertised, tables, count, section_count, in_table = set(), 0, 0, 0, 0, False
    for line in evidence_lines(root, ref, failed):
        if not in_table:
            sections = re.fullmatch(r'\s*Number of section headers:[ \t]+(?:0[ \t]+\((\d+)\)|(\d+))[ \t]*', line)
            if sections:
                section_count = int(sections[1] or sections[2])
            if line.startswith("Symbol table '.dynsym' contains"):
                tables += 1
                header = DYNSYM_TABLE.fullmatch(line)
                if tables == 1 and header:
                    advertised, in_table = int(header[1]), True
            continue
        if not line:
            in_table = False
            continue
        row = DYNSYM_ROW.fullmatch(line)
        if not row:
            continue
        index, typ, binding, visibility, section, name = row.groups()
        if int(index) != count:
            details.add('INDEX_SEQUENCE_MISMATCH')
        if (typ not in ('NOTYPE','OBJECT','FUNC','SECTION','FILE','COMMON','TLS','IFUNC','GNU_IFUNC')
                or binding not in ('LOCAL','GLOBAL','WEAK','UNIQUE','GNU_UNIQUE')
                or visibility not in ('DEFAULT','INTERNAL','HIDDEN','PROTECTED')):
            details.add('UNSUPPORTED_ROW_FIELDS')
        if count == 0 and ((typ,binding,visibility,section) != ('NOTYPE','LOCAL','DEFAULT','UND')
                           or (name or '').strip()):
            details.add('NULL_ROW_MISMATCH')
        if count and not (name or '').strip():
            details.add('UNNAMED_NONZERO_LOCAL_ROW' if binding == 'LOCAL' else 'UNNAMED_NONZERO_NONLOCAL_ROW')
            if binding == 'LOCAL':
                if section == 'UND':
                    details.add('UNNAMED_NONZERO_LOCAL_UND_ROW')
                elif (typ in ('SECTION','NOTYPE') and re.fullmatch(r'[0-9]+', section)
                      and 0 < int(section) < section_count and visibility in
                          ('DEFAULT','INTERNAL','HIDDEN','PROTECTED')):
                    details.add('UNNAMED_NONZERO_LOCAL_ANCHOR_SHAPE')
                else:
                    details.add('UNNAMED_NONZERO_LOCAL_OTHER_ROW')
        if count and name and '[...]' in name:
            details.add('TRUNCATED_ROW_NAME')
        count += 1
    if tables != 1 or not advertised or advertised != count:
        details.add('TABLE_COUNT_MISMATCH')
    return details or {'ROW_DETAIL_NOT_REPRODUCED'}


def readelf_receipts(root):
    receipts = {}
    path = os.path.join(root, 'collection.log')
    if not os.path.isfile(path):
        return receipts
    with open(path, encoding='utf-8') as stream:
        while line := stream.readline(CHUNK + 1):
            if len(line) > CHUNK:
                raise ValueError('collection receipt exceeds decoder limit')
            row = json.loads(line)
            argv = row.get('argv') or ()
            if not argv or not os.path.basename(argv[0]).endswith('readelf'):
                continue
            stage = 'PRIMARY' if '--dyn-syms' in argv else 'RELOCATION' if '-r' in argv else None
            pair = (row.get('stdout_evidence'), row.get('stderr_evidence'))
            if stage and all(isinstance(ref, str) and EVIDENCE_REF.fullmatch(ref) for ref in pair):
                status = set()
                code, error = row.get('returncode'), row.get('error')
                if (type(code) is int and code != 0) or (isinstance(error, str) and error):
                    status.add(stage + '_COLLECTION_FAILED')
                if row.get('stdout_truncated') is True or row.get('stderr_truncated') is True:
                    status.add(stage + '_OUTPUT_TRUNCATED')
                if (type(code) is not int or not isinstance(error, str)
                        or any(type(row.get(field)) is not bool for field in ('stdout_truncated','stderr_truncated'))):
                    status.add('COLLECTOR_RECEIPT_UNAVAILABLE')
                key = (stage, pair)
                value = frozenset(status)
                if key in receipts and receipts[key] != value:
                    value = frozenset({'COLLECTOR_RECEIPT_AMBIGUOUS'})
                receipts[key] = value
    return receipts


def normalized_duplicate_name(row):
    name = row.get('name') or ''
    return re.sub(r'(?<=\S) \(\d+\)$', '', name) if '@' in name else name


def duplicate_predicate(obj, names, receipts, root, failed):
    """Replay from persisted structural checks, tool receipts and raw stderr."""
    blocked, unavailable, row_details = set(), set(), set()
    markers = obj.get('export_inventory_diagnostics')
    if not isinstance(markers, list):
        unavailable.add('STRUCTURAL_CHECKS_UNAVAILABLE')
        markers = ()
    if 'DYNSYM_ROWS_INCONSISTENT' in markers:
        blocked.add('ROWS_INCONSISTENT')
    if not all(obj.get(k) for k in ('machine','class','endianness','type')):
        blocked.add('HEADER_FIELDS_MISSING')

    # The report stores exports after version-node filtering, and imports with their
    # observed section and version requirement mapping. Replay the same name key.
    exports = [row for row in obj.get('exports', ()) if normalized_duplicate_name(row) in names]
    imports = [row for row in obj.get('imports', ()) if normalized_duplicate_name(row) in names]
    if exports or any(row.get('section') not in (None, 'UND') for row in imports):
        blocked.add('DUPLICATE_DEFINED_ENTRY')
    counts = C(normalized_duplicate_name(row) for row in exports + imports)
    if (not names or counts.keys() != names or any(n < 2 for n in counts.values())
            or any(row.get('section') is None for row in imports)):
        unavailable.add('DUPLICATE_ROWS_UNAVAILABLE')
    if 'VERSION_RECORDS_INCONSISTENT' in markers:
        blocked.add('VERSION_RECORDS_INCONSISTENT')
        definitions = {row.get('name') for row in obj.get('version_definitions', ())}
        requirements = {row.get('name') for row in obj.get('version_requirements', ())}
        if (any(row.get('version') and row['version'] not in definitions for row in exports)
                or any(row.get('version') and (row['version'] not in requirements
                       or (row.get('version_index') is not None and not row.get('version_file')))
                       for row in imports)):
            blocked.add('DUPLICATE_VERSION_MISMATCH')

    refs = obj.get('export_inventory_evidence') or obj.get('evidence') or ()
    exact, first, evidence_complete = False, None, True
    if len(refs) not in (2, 4):
        unavailable.add('READELF_EVIDENCE_UNAVAILABLE')
        return blocked, unavailable, first, row_details
    if 'ROWS_INCONSISTENT' in blocked:
        try:
            row_details = dynsym_row_details(root, refs[0], failed)
        except READ_ERRORS:
            unavailable.add('ROW_DETAIL_UNAVAILABLE')
    for offset, stage in ((0, 'PRIMARY'), (2, 'RELOCATION'))[:len(refs)//2]:
        pair = tuple(refs[offset:offset+2])
        for code in receipts.get((stage, pair), ('COLLECTOR_RECEIPT_UNAVAILABLE',)):
            (unavailable if code.startswith('COLLECTOR_RECEIPT_') else blocked).add(code)
        try:
            matched, rejected, template = warning_evidence(root, pair[1], failed)
        except READ_ERRORS:
            evidence_complete = False
            unavailable.add('READELF_EVIDENCE_UNAVAILABLE')
            continue
        exact |= matched
        blocked.update(rejected)
        if first is None:
            first = template
    if evidence_complete and not exact and not blocked.intersection({'READELF_TEXT_UNMATCHED','OTHER_DIAGNOSTIC'}):
        blocked.add('SH_INFO_WARNING_MISSING')
    return blocked, unavailable, first, row_details


receipts = section('collection_log',lambda:readelf_receipts(r),{})


class ManifestStats:
    def __init__(self, side):
        self.side = side
        self.total = self.without_build = self.reloc_objects = self.reloc_entries = self.bad = 0
        self.identities, self.bad_identities = C(), C()
        self.byte_identities, self.duplicate_bytes, self.duplicate_paths = set(), C(), C()
        self.digest_paths = set()
        self.duplicate_shapes, self.duplicate_sources = C(), C()
        self.role_type, self.path_class, self.shape = C(), C(), C()
        self.flags, self.sigs = C(), C()
        self.unflagged = C()
        self.dup_outcomes, self.dup_blocked, self.dup_unavailable, self.dup_templates = C(), C(), C(), C()
        self.dup_row_details, self.dup_blocker_sets = C(), C()
        self.dup_anchor_rows = 0
        self.dup_placeholder_rows = None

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
        stats.inspect(self.side,o)
        role = fixed(o.get('elf_runtime_role'),ROLES)
        typ = elf_type(o)
        leaf = o.get('package_path') or o.get('path')
        pc = path_class(leaf)
        sha = o.get('sha256')
        sha_key = (leaf,sha) if leaf and isinstance(sha,str) and re.fullmatch(r'[a-f0-9]{64}',sha) else None
        if sha_key:
            self.byte_identities.add(sha_key)
            self.digest_paths.add(leaf)
        dups = set(o.get('duplicate_dynsym_identities') or [])
        if dups or o.get('export_inventory_reason_code')=='DUPLICATE_DYNSYM_IDENTITY':
            self.duplicate_shapes[f'{role}/{typ}/{pc}'] += 1
            self.duplicate_paths[leaf] += 1
            if sha_key:
                self.duplicate_bytes[sha_key] += 1
            blocked, unavailable, first, row_details = duplicate_predicate(o, dups, receipts, r, failed)
            recorded = (o.get('export_inventory_complete') is True
                        and o.get('export_inventory_status') == 'COMPLETE'
                        and IMPORT_DUPLICATE_DIAGNOSTICS <= set(o.get('export_inventory_diagnostics') or ()))
            if recorded and blocked:
                unavailable.add('RECORDED_OUTCOME_CONFLICT')
            if not (recorded or blocked or unavailable):
                unavailable.add('APPLIED_OUTCOME_NOT_RECORDED')
            self.dup_outcomes['blocked' if blocked else 'applied' if recorded else 'unverified'] += 1
            rows = o.get('local_anchor_rows')
            if type(rows) is int and rows >= 0:
                self.dup_anchor_rows += rows
            rows = o.get('local_placeholder_rows')
            if type(rows) is int and rows >= 0:
                self.dup_placeholder_rows = (self.dup_placeholder_rows or 0) + rows
            self.dup_blocked.update(blocked)
            if blocked:
                self.dup_blocker_sets['+'.join(sorted(blocked))] += 1
            self.dup_unavailable.update(unavailable)
            self.dup_row_details.update(row_details)
            if first is not None:
                self.dup_templates[first if first in self.dup_templates or len(self.dup_templates) < 16
                                   else 'additional templates'] += 1
        self.role_type[f'{role}/{typ}'] += 1
        self.path_class[pc] += 1
        if o.get('export_inventory_status') != 'UNKNOWN' and not dups:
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
        if dups:
            norm = lambda n: re.sub(r'(?<=\S) \(\d+\)$', '', n or '')
            ex = C(norm(x.get('name')) for x in o.get('exports') or [])
            im = C(norm(x.get('name')) for x in o.get('imports') or [])
            src = set()
            for d in dups:
                matches = {label for label, seen in (('export+export',ex[d]>1),('import+import',im[d]>1),
                                                     ('export+import',ex[d]>0 and im[d]>0)) if seen}
                src.update(matches or {'unmatched'})
            self.duplicate_sources.update(src)
            for x in src: f.add('duplicates_' + x)
            dex = [x for x in o.get('exports') or [] if norm(x.get('name')) in dups]
            for x in {f"dup_export_{fixed(x.get('binding'), {'GLOBAL','WEAK','UNIQUE','GNU_UNIQUE'})}_{fixed(x.get('type'), {'FUNC','OBJECT','NOTYPE','TLS','IFUNC','GNU_IFUNC','COMMON'})}_{'versioned' if '@' in (x.get('name') or '') else 'unversioned'}" for x in dex}:
                f.add(x)
            f.add('duplicate_names_' + ('1' if len(dups) == 1 else '2-9' if len(dups) < 10 else '10-99' if len(dups) < 100 else '100+'))
        if not dups and o.get('export_inventory_reason_code')=='DUPLICATE_DYNSYM_IDENTITY':
            self.duplicate_sources['unavailable'] += 1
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
            if p in failed:
                continue
            def preview_evidence():
                reader = gzip.open if p.endswith('.gz') else open
                with reader(p, 'rb') as evidence:
                    return evidence.read(1024 * 1024 + 1)
            preview = section('evidence',preview_evidence,b'')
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
        identical = sum(n for key,n in self.duplicate_bytes.items() if key in other.byte_identities)
        compared = sum(n for (path,_),n in self.duplicate_bytes.items() if path in other.digest_paths)
        print('duplicate_identity_objects',side,self.duplicate_shapes.total(),
              'by_role_elf_type_path_class',dict(sorted(self.duplicate_shapes.items())),
              'duplicate_source',dict(sorted(self.duplicate_sources.items())),
              'byte_identical_on_other_side',identical,'different_sha256_on_other_side',compared-identical,
              'identity_unverified',self.duplicate_shapes.total()-compared)
        if self.duplicate_shapes:
            print('d_dup_import',side,'objects',self.duplicate_shapes.total(),
                  'outcomes',dict(sorted(self.dup_outcomes.items())),
                  'local_anchor_rows',self.dup_anchor_rows,
                  'local_placeholder_rows',self.dup_placeholder_rows if self.dup_placeholder_rows is not None else 'not recorded',
                  'blocked_by',dict(sorted(self.dup_blocked.items())),
                  'top_blocker_combinations',top(self.dup_blocker_sets,12),
                  'unverified_by',dict(sorted(self.dup_unavailable.items())),
                  'row_details',dict(sorted(self.dup_row_details.items())),
                  'first_unmatched_warning_templates',dict(sorted(self.dup_templates.items())))


manifests = {side:ManifestStats(side) for side in SIDES}
for side, source in manifests.items():
    data = section(side+'_manifest',lambda:read_manifest(r,side,manifest_files,source.collect,failed))
    stats.available[side] = data is not None and ('elf_objects',) in data
    if not stats.available[side]:
        print('manifest_unavailable',side)
stats.describe()
for side,other in (('baseline','candidate'),('candidate','baseline')):
    manifests[side].describe(manifests[other])
def extraction_errors():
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
section('extraction_errors',extraction_errors)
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
