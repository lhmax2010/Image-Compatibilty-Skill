"""Test-object scope and report accounting."""
from collections import Counter, defaultdict
from hashlib import sha256
import re


TEST_PATH_PATTERNS = (
    r'(?:^|/)(?:testcase|tests?|unittests?|gtest|usr-ut)(?:/|$)',
    r'(?:-ut|_ut|-test|_test|unittests|-tests)$',
)


class TestScope:
    def __init__(self, config):
        setting = config.get('scope', {})
        self.mode = setting.get('test_binaries', 'report')
        self.patterns = tuple(setting.get('test_paths', TEST_PATH_PATTERNS))
        self.regex = tuple(map(re.compile, self.patterns))
        self.active = set(config['analysis']['modes'])
        self.objects = {}

    def matches(self, path):
        return (self.mode != 'gate' and isinstance(path,str) and bool(path)
                and any(pattern.search(path) for pattern in self.regex))

    def register(self, key, path):
        if self.matches(path):
            self.objects[key] = path
            return True
        return False

    def scoped(self, key):
        return key in self.objects or (isinstance(key,str) and key.startswith('/') and not key.startswith(('/@repository/','/@rpm/')) and self.matches(key))

    def consume_manifest(self, *manifests):
        for manifest in manifests:
            for obj in manifest['elf_objects']:
                self.register(obj['path'],obj.get('package_path') or obj['path'])

    def apply(self, item, *, path=None, key=None):
        if self.mode == 'gate' or item['dimension'] not in self.active:
            return item
        if item.get('scope') == 'TEST':
            return None if self.mode == 'exclude' else item
        subject = key or item.get('consumer_path') or item.get('consumer') or item['component']
        if path is None:
            path = self.objects.get(subject, subject if isinstance(subject,str) and subject.startswith('/') and not subject.startswith(('/@repository/','/@rpm/')) else None)
        if not self.register(subject,path):
            return item
        if self.mode == 'exclude':
            return None
        original = item.get('reason_code') or 'UNCLASSIFIED'
        old_id = item['id']
        scoped = item | {'scope':'TEST','id':'TC-'+sha256((old_id+'|TEST').encode()).hexdigest()[:16]}
        if item.get('scope'):
            scoped['scope_original'] = item['scope']
        if item['status'] == 'INCOMPATIBLE':
            scoped.update(status='UNKNOWN',severity='LOW',reason_code='TEST_BINARY_SCOPE',
                          scope_original_reason=original)
        scoped.pop('review',None)
        scoped.pop('review_state',None)
        return scoped

    def summary(self, findings):
        observations = defaultdict(Counter)
        for item in findings:
            if item.get('scope') != 'TEST':
                continue
            component = item['component']
            key = component if component in self.objects else item.get('consumer_path') or item.get('consumer') or component
            original = item.get('scope_original_reason') or item.get('reason_code') or 'UNCLASSIFIED'
            observations[key][original] += 1
        rows = []
        totals = Counter()
        for key,path in sorted(self.objects.items()):
            original = observations[key]
            totals.update(original)
            rows.append({'component':key,'path':path,'findings':sum(original.values()),
                         'by_original_reason':dict(sorted(original.items()))})
        return {'objects':len(rows),'findings':totals.total(),'by_original_reason':dict(sorted(totals.items()))},rows
