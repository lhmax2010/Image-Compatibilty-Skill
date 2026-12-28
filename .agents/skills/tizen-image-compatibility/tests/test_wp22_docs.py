"""Current identifiers derive from VERSION; history keeps its original context."""
import importlib.util,sys,unittest
from pathlib import Path
from test_framework import SKILL
class CurrentDocumentationTests(unittest.TestCase):
    def tools(self):
        root=SKILL.parents[2];folder=root/'tools'
        if not (folder/'check_documentation.py').is_file():self.skipTest('REPOSITORY_DOCUMENTATION_NOT_SHIPPED')
        sys.path.insert(0,str(folder));self.addCleanup(lambda:sys.path.remove(str(folder)))
        spec=importlib.util.spec_from_file_location('wp22_documentation',folder/'check_documentation.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        return module
    def test_current_documents_exactly_follow_version_source(self):
        module=self.tools();self.assertEqual(module.sync(check=True),[])
        from sync_current_docs import TARGETS,ROOT
        version=(SKILL/'VERSION').read_text().strip()
        for name in TARGETS:self.assertIn('Exact version: '+version,(ROOT/name).read_text())
    def test_all_relative_navigation_files_resolve(self):
        self.assertEqual(self.tools().missing(),[])
    def test_historical_records_are_indexed_not_current_acceptance(self):
        module=self.tools();root=module.ROOT
        self.assertTrue((root/'docs/history/RELEASE_ACCEPTANCE.md').is_file())
        self.assertFalse((root/'RELEASE_ACCEPTANCE.md').exists())
        self.assertIn('not current-version approval',(root/'docs/history/README.md').read_text())
        text=(root/'docs/acceptance/CURRENT_ACCEPTANCE.template.md').read_text()
        for field in ('Python version','Commit','every skipped','SHA-256'):
            self.assertIn(field.lower(),text.lower())
