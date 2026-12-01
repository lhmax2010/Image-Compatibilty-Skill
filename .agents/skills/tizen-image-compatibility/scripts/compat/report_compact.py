"""Lossless report encoding. Finding identity remains on the decoded record."""
from .core import canonical, write_json
from .report_io import finding_cells, open_payload
import json


TEXT_COLUMNS = ('potential_impact', 'recommended_action', 'detection_method')
REPEATED_FIELDS = ('package_ownership', 'evidence')
REVIEW_FIELDS = ('group_review_id', 'package', 'soname', 'path', 'symbol', 'demangled', 'rationale_code')
COVERAGE_FILE = 'coverage-details.json.gz'


class ReportTables:
    def __init__(self):
        self.texts, self.report_values = [], []
        self._texts, self._values = {}, {}

    @staticmethod
    def intern(value, index, rows):
        key = canonical(value)
        if key not in index:
            index[key] = len(rows)
            rows.append(value)
        return index[key]

    def ref(self, value):
        return {'$value': self.intern(value, self._values, self.report_values)}

    def encode(self, finding):
        item = dict(finding)
        text = {key:item.pop(key) for key in TEXT_COLUMNS if key in item}
        if text:
            item['text_ref'] = self.intern(text, self._texts, self.texts)
        for key in REPEATED_FIELDS:
            value = item.get(key)
            if value is not None and len(canonical(value)) > 20:
                item[key] = self.ref(value)
        if 'review' in item:
            item['review'] = {key:self.ref(value) if key in REVIEW_FIELDS and value and len(canonical(value)) > 20
                              else value for key,value in item['review'].items()}
        for side in ('baseline', 'candidate'):
            symbol = item.get(side)
            if isinstance(symbol,dict) and '$symbol' in symbol:
                path, name = symbol['$symbol']
                item[side] = {'$symbol':[self.ref(path),name]}
        return item


def lookup_value(table, index):
    if type(index) is not int or not 0 <= index < len(table):
        raise ValueError('Unresolved compact report reference')
    return table[index]


def decode(item, texts, values):
    def value(ref):
        return lookup_value(values, ref['$value']) if isinstance(ref,dict) and set(ref)=={'$value'} else ref

    decoded = {key:value(v) if key in REPEATED_FIELDS else v for key,v in item.items() if key != 'text_ref'}
    if 'text_ref' in item:
        decoded.update(lookup_value(texts,item['text_ref']))
    if 'review' in item:
        decoded['review'] = {k:value(v) for k,v in item['review'].items()}
    for side in ('baseline','candidate'):
        ref = item.get(side)
        if isinstance(ref,dict) and '$symbol' in ref:
            path, name = ref['$symbol']
            decoded[side] = {'$symbol':[value(path),name]}
    return decoded


def compact_csv_cells(original, encoded, columns):
    row = original | {key:'' for key in TEXT_COLUMNS}
    row['text_ref'] = encoded.get('text_ref','')
    for key in ('baseline','candidate','evidence'):
        if isinstance(encoded.get(key), dict) and any(k in encoded[key] for k in ('$value','$symbol')):
            row[key] = encoded[key]
    return finding_cells(row,columns)


def save_coverage(output, coverage, artifacts=None):
    """Retain all required checks and limitations in a bounded report artifact."""
    detail = {}
    overview = {}
    for dimension, info in coverage.items():
        detail[dimension] = []
        overview[dimension] = info | {'units':[]}
        for unit in info['units']:
            if len(unit['required_checks']) < 2:
                overview[dimension]['units'].append(unit)
                continue
            detail[dimension].append({key:unit[key] for key in ('required_checks','limitations')})
            overview[dimension]['units'].append(unit | {'required_checks':{'$checks':len(detail[dimension])-1},
                                                          'limitations':{'$checks':len(detail[dimension])-1}})
    write_json(output/COVERAGE_FILE,detail,compact=True,artifacts=artifacts)
    return overview


def resolve_coverage(source, results):
    coverage = results['coverage']
    if 'coverage_details_file' not in results:
        return coverage
    if results['coverage_details_file'] != COVERAGE_FILE:
        raise ValueError('Invalid coverage detail filename')
    path = source/COVERAGE_FILE
    if path.is_symlink():
        raise ValueError('Coverage detail must be a regular report file')
    with open_payload(path) as stream:
        detail = json.load(stream)
    return {dim:info | {'units':[unit | lookup_value(detail[dim],unit['required_checks']['$checks'])
                                if isinstance(unit['required_checks'],dict) else unit for unit in info['units']]}
            for dim,info in coverage.items()}
