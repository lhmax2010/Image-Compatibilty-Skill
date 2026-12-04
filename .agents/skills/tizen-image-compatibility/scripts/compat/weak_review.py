"""Owner decisions for complete export observations with no known importer."""
from collections import Counter, defaultdict
import csv
import io
import tempfile

from .core import DEFAULTS, InputError, canonical, digest
from .elf import elf_object_kind
from .report_io import csv_rows


PENDING = 'WEAK_CXX_EXPORT_REMOVED_UNREFERENCED'
TITLE = 'Export removals pending owner review'
KINDS = {
    'WEAK_CXX': ('weak_cxx_export_removal','WEAK_CXX_EXPORT','weak C++'),
    'UNIQUE_CXX': ('unique_cxx_export_removal','UNIQUE_CXX_EXPORT','unique C++'),
    'EXECUTABLE_EXPORT': ('executable_export_removal','EXECUTABLE_EXPORT','program exports'),
}
GROUP_KIND_COLUMNS = tuple(KINDS)
RATIONALE = (
    'C++ template instantiations, inline functions, and the vtables, typeinfo and thunks of classes without a key '
    'function have *vague linkage*. Every object file that uses one emits its own weak copy, and the dynamic linker '
    'binds all users to one of the available copies. A program compiled against the same headers therefore normally '
    "carries its own copy and does not need this library to export it. Clang and GCC make different inlining, "
    'instantiation and visibility decisions, so a library built with Clang often exports fewer of these copies. '
    'No analyzed program or library imports any of the listed symbols. The remaining risk is a consumer outside the '
    "analyzed set that was built to import the library's copy instead of emitting its own, for example through "
    'extern template declarations or explicit instantiation in the library. That cannot be checked statically here, '
    'so each entry waits for owner review.'
)
UNIQUE_RATIONALE = (
    'GCC marks vague-linkage data such as template static members, function-local statics of inline functions, '
    'guard variables and some typeinfo as STB_GNU_UNIQUE. The dynamic linker keeps one instance per process. '
    'Clang emits weak copies for this data, so each user can carry its own. No analyzed object imports the '
    'removed symbol. Review consumers outside the analyzed set and RTLD_LOCAL plugins that may rely on a shared instance.'
)
EXECUTABLE_RATIONALE = (
    'A program can expose dynamic exports to plugins it loads that call back into it. No analyzed object imports '
    'the removed symbol. Review plugins outside the analyzed set before accepting the removal.'
)
RATIONALES = (RATIONALE, UNIQUE_RATIONALE, EXECUTABLE_RATIONALE)

COLUMNS = ('review_id', 'package', 'soname', 'path', 'symbol', 'demangled', 'cxx_class', 'binding', 'type', 'size', 'version',
           'observed_importers_baseline', 'observed_importers_candidate', 'rationale_code',
           'review_decision', 'reviewer', 'review_note')


GROUP_COLUMNS = ('review_id', 'package', 'soname', 'path', 'symbols', 'cxx_class_counts',
                 'examples', 'review_decision', 'reviewer', 'review_note')
DECISION_COLUMNS = ('review_decision', 'reviewer', 'review_note')
EMPTY_DECISION = ('', '', '')


def pending_headline(review):
    if review.get('status') != 'PENDING':
        return ''
    counts = review.get('by_kind',{})
    parts = ', '.join(f"{label} {counts.get(kind,{}).get('pending',0)}"
                      for kind,(_,_,label) in KINDS.items())
    return f"Owner review: {review['pending']} removals pending ({parts})."


class Review:
    def __init__(self, paths=None):
        self.decisions = {}
        self.digests = []
        for path in paths if isinstance(paths, (list, tuple)) else (paths,) if paths else ():
            self.read(path)
        self.sha256 = self.digests[0] if len(self.digests) == 1 else None

    def read(self, path):
        payload = path.read_bytes()
        self.digests.append(digest(payload))
        try:
            reader = csv.DictReader(io.StringIO(payload.decode('utf-8-sig'), newline=''))
            if not {'review_id', *DECISION_COLUMNS} <= set(reader.fieldnames or ()):
                raise InputError('Review CSV requires review_id, review_decision, reviewer and review_note')
            for row in reader:
                key = row['review_id']
                decision = (row['review_decision'] or '').strip().upper()
                if not key or decision not in ('', 'ACCEPT', 'REJECT'):
                    raise InputError('Review CSV contains an invalid ID or decision')
                value = (decision, row['reviewer'] or '', row['review_note'] or '')
                if key in self.decisions and self.decisions[key] != value:
                    raise InputError('Review CSV has conflicting decisions for one review ID')
                self.decisions[key] = value
        except (UnicodeError, csv.Error) as exc:
            raise InputError('Invalid review CSV') from exc

    def grade(self, item, obj, package, *, policy=None, symbol=None):
        policy = policy or DEFAULTS['policy']
        context = item['removal_context']
        observed = context.get('observed_importers',{})
        if item['status'] != 'INCOMPATIBLE' or any(observed.get(side)!=0 for side in ('baseline','candidate')):
            return
        reason = item.get('reason_code')
        removed = reason == 'EXPORT_REMOVED'
        choices = (
            ('UNIQUE_CXX', removed and context['binding'] in ('UNIQUE','GNU_UNIQUE') and context['cxx_class']!='c'),
            ('WEAK_CXX', removed and context['binding']=='WEAK' and context['cxx_class']!='c'),
            ('EXECUTABLE_EXPORT', reason in ('EXPORT_REMOVED','DEFAULT_VERSION_LOOKUP_LOST')
             and elf_object_kind(obj)=='executable'),
        )
        kind = next((k for k,applicable in choices if applicable and policy.get(KINDS[k][0],'review')=='review'),None)
        if not kind:
            return
        symbol = symbol or item['baseline']
        pending_code = KINDS[kind][1] + '_REMOVED_UNREFERENCED'
        path = obj.get('package_path', obj['path'])
        soname = obj.get('soname')
        prefix = 'WEAK' if kind=='WEAK_CXX' else kind
        ident = prefix+'-'+digest(canonical([package, soname or path, symbol['name']]).encode())
        group_id = 'WEAK-GROUP-' + digest(canonical([package, soname or path]).encode())
        group = self.decisions.get(group_id, EMPTY_DECISION)
        direct = self.decisions.get(ident, EMPTY_DECISION)
        decision, reviewer, note = direct if direct[0] else group
        grade = {'': ('UNKNOWN','LOW',pending_code,'PENDING_OWNER_REVIEW'),
                 'ACCEPT': ('COMPATIBLE','INFO',KINDS[kind][1]+'_REMOVAL_ACCEPTED','ACCEPTED'),
                 'REJECT': ('INCOMPATIBLE','HIGH',KINDS[kind][1]+'_REMOVAL_REJECTED','REJECTED')}
        item['status'], item['severity'], item['reason_code'], item['review_state'] = grade[decision]
        item['review'] = dict(review_id=ident, package=package, soname=soname, path=path, symbol=symbol['name'],
                              cxx_class=context['cxx_class'], rationale_code=pending_code, review_decision=decision,
                              reviewer=reviewer, review_note=note, **{k:symbol.get(k) for k in ('binding','type','size','version')},
                              **{'observed_importers_'+k:v for k,v in context['observed_importers'].items()})
        item['potential_impact'] = ('Weak C++ export removed with no observed importer. See the owner-review rationale.'
                                    if kind=='WEAK_CXX' else 'Export contract removed with no observed importer. See the owner-review rationale.')
        item['recommended_action'] = 'Review consumers outside the analyzed set.'
        item['id'] = 'TC-' + digest(canonical({k:v for k,v in item.items() if k != 'id'}).encode())[:16]
        # Group metadata describes how the decision was supplied. Leave the
        # existing Finding ID for an identical effective decision unchanged.
        item['review'].update(group_review_id=group_id,review_kind=kind)
        if group[0]:
            item['review']['group_decision'] = list(group)
            if not direct[0]:
                item['review']['decision_inherited'] = True

    def summary(self, findings):
        records = review_records(findings)
        counts = Counter(item['review_decision'] for item in records)
        categorized = defaultdict(Counter)
        for item in records:
            categorized[item.get('review_kind','WEAK_CXX')][item['review_decision']] += 1
        by_kind = {kind:{'required':c.total(),'pending':c[''],'accepted':c['ACCEPT'],'rejected':c['REJECT']}
                   for kind,c in sorted(categorized.items())}
        groups = {item['group_review_id'] for item in records}
        unmatched = sorted(self.decisions.keys() - groups - {item['review_id'] for item in records})
        return dict(groups_required=len(groups),
                    groups_pending=len({item['group_review_id'] for item in records if not item['review_decision']}),
                    required=len(records), accepted=counts['ACCEPT'], rejected=counts['REJECT'],
                    pending=counts[''], unmatched=len(unmatched),
                    status='PENDING' if counts[''] else 'COMPLETE' if records else 'NONE',
                    by_kind=by_kind, decisions_sha256=self.sha256, decision_files_sha256=self.digests, review_unmatched=unmatched)


def review_records(findings):
    return list({item['review']['review_id']:item['review'] for item in findings if 'review' in item}.values())


def export(output, findings, tools, write_csv=True, predecoded=False):
    records = review_records(findings)
    groups = defaultdict(list)
    all_groups = defaultdict(list)
    names = sorted({row['symbol'].partition('@')[0] for row in records
                    if '\n' not in row['symbol'] and '\r' not in row['symbol']})
    demangled = {}
    if predecoded:
        demangled = {r['symbol'].partition('@')[0]:r.get('demangled','') for r in records}
    elif tools and names:
        if binary := tools.path('c++filt'):
            with tempfile.TemporaryFile(dir=output) as stream:
                stream.write(('\n'.join(names)+'\n').encode())
                stream.seek(0)
                result = tools.run([binary], stdin=stream, max_capture_bytes=64*1024**2, full_output=True)
            lines = result['stdout'].splitlines()
            if not (result['returncode'] or result['stdout_truncated']) and len(lines) == len(names):
                demangled = dict(zip(names, lines))
        else:
            tools.records.append({'tool':'c++filt', 'reason_code':'TOOL_UNAVAILABLE'})
    for row in records:
        row['demangled'] = demangled.get(row['symbol'].partition('@')[0], '')
        all_groups[row['group_review_id']].append(row)
        if not row['review_decision']:
            groups[row['package'] or '', row['soname'] or row['path']].append(row)
    for item in findings:
        if 'review' in item:
            symbol = item['review']['symbol'].partition('@')[0]
            item['review']['demangled'] = demangled.get(symbol,'')
    if write_csv:
        def summary_rows():
            for ident, members in sorted(all_groups.items(), key=lambda pair: (pair[1][0].get('priority_tier',3),-len(pair[1]),pair[0])):
                row = members[0]
                examples = list(dict.fromkeys(r['demangled'] for r in members if r['demangled']))[:5]
                decision = next((m['group_decision'] for m in members if 'group_decision' in m), EMPTY_DECISION)
                by_kind = Counter(m.get('review_kind','WEAK_CXX') for m in members)
                yield {key:row[key] for key in ('package', 'soname', 'path')} | {
                    kind:by_kind[kind] for kind in GROUP_KIND_COLUMNS} | dict(
                    review_id=ident, priority_tier=row.get('priority_tier',3), symbols=len(members), cxx_class_counts=dict(Counter(m['cxx_class'] for m in members)),
                    examples='; '.join(examples), **dict(zip(DECISION_COLUMNS, decision)))

        def detail_rows():
            for row in records:
                if row.get('decision_inherited'):
                    yield row | dict(zip(DECISION_COLUMNS, EMPTY_DECISION))
                else:
                    yield row

        csv_rows(output/'weak-export-review.csv', GROUP_COLUMNS+GROUP_KIND_COLUMNS+('priority_tier',), summary_rows())
        csv_rows(output/'weak-export-review-details.csv', COLUMNS+('group_review_id','review_kind','priority_tier','symbol_tag','replacement_names','match'), detail_rows())
    return groups
