"""Large reports keep complete machine data and a bounded offline HTML index."""
import csv
import json
from test_framework import Environment
from compat.core import finding
from compat.report import build_results,generate


class PagingTests(Environment):
    def test_large_index_budget_and_filtered_pages_do_not_lose_findings(self):
        findings=[finding('elf','/lib/fixture.so','fixture-'+str(i),None,None,'UNKNOWN',
                          impact='x'*2048) for i in range(2001)]
        a,b=self.blank(),self.blank();results=build_results(a,b,findings,[],[],self.config)
        generate(self.output,a,b,results,self.config)
        self.assertLessEqual((self.output/'index.html').stat().st_size,2*1024**2)
        catalog=json.loads((self.output/'report-pages/catalog.json').read_text())
        self.assertEqual(catalog['findings']['total'],2001)
        ids=[]
        for file in sorted((self.output/'report-pages').glob('findings-*.json')):
            data=json.loads(file.read_text());self.assertLessEqual(len(data['rows']),100)
            ids.extend(row['id'] for row in data['rows'])
        self.assertEqual(ids,[f['id'] for f in findings])
        with (self.output/'findings.csv').open() as stream:
            self.assertEqual([r['id'] for r in csv.DictReader(stream)],ids)
        self.assertEqual(len(json.loads((self.output/'results.json').read_text())['findings']),len(ids))

    def test_single_untrusted_large_value_is_not_embedded_in_index(self):
        row=finding('elf','<script>fixture</script>'+'x'*(2*1024**2),'fixture',None,None)
        a,b=self.blank(),self.blank();results=build_results(a,b,[row],[],[],self.config)
        generate(self.output,a,b,results,self.config)
        self.assertLessEqual((self.output/'index.html').stat().st_size,2*1024**2)
        pages=''.join(p.read_text() for p in (self.output/'report-pages').glob('*.html'))
        self.assertNotIn('<script>fixture</script>',pages)
        self.assertIn('&lt;script&gt;fixture&lt;/script&gt;',pages)
