"""Plain differences stay traceable without changing compatibility histograms."""
import csv,json
from test_framework import Environment


class Day2ObservationTests(Environment):
    def row(self,reason,component='/asset',**kw):
        return {'id':'TC-synthetic-'+reason,'component':component,'reason_code':reason,'status':'UNKNOWN',
                'analysis_origin':'structured_analysis_v1_4',**kw}

    def test_plain_differences_are_observations_and_originals_unchanged(self):
        from compat.observations import partition
        rows=[self.row(r) for r in ('ROOTFS_CONTENT_CHANGED','SECTION_LAYOUT_CHANGED','PROGRAM_HEADER_CHANGED','STRUCTURE_EVIDENCE_INCOMPLETE')]
        original=self.row('SECTION_LAYOUT_CHANGED');original.pop('analysis_origin');rows.append(original)
        risks,observations=partition(rows,{},{});self.assertEqual(risks,[original]);self.assertEqual(len(observations),4)
        self.assertTrue(all(r['status']=='OBSERVED_DIFFERENCE' for r in observations));self.assertTrue(all(r['status']=='UNKNOWN' for r in rows))

    def test_closed_risk_list_and_qualified_removed_files_only(self):
        from compat.observations import partition
        a={'elf_objects':[{'path':'/elf'}],'packages':[{'files':['/owned']} ]}
        rows=[self.row('TEXTREL_ADDED'),self.row('DYNAMIC_FLAGS_RISK'),self.row('ROOTFS_ENTRY_REMOVED','/elf'),
              self.row('ROOTFS_ENTRY_REMOVED','/owned'),self.row('ROOTFS_ENTRY_REMOVED','/unowned')]
        risks,observations=partition(rows,a,{})
        self.assertEqual(len(risks),4);self.assertEqual([r['component'] for r in observations],['/unowned'])

    def test_plain_rootfs_change_does_not_inflate_cli_findings_and_has_csv(self):
        import tizen_compat
        roots=[self.base/s for s in ('baseline','candidate')]
        for root,text in zip(roots,('old','new')):root.mkdir();(root/'asset').write_text(text)
        out=self.base/'observation-report'
        self.assertEqual(tizen_compat.main(['--baseline',str(roots[0]),'--candidate',str(roots[1]),'--mode','static','--output',str(out)]),0)
        with (out/'findings.csv').open(newline='') as f:self.assertNotIn('ROOTFS_CONTENT_CHANGED',{r['reason_code'] for r in csv.DictReader(f)})
        summary=json.loads((out/'run-summary.json').read_text());self.assertEqual(summary['observations_by_reason']['ROOTFS_CONTENT_CHANGED'],1)
        with (out/'observations.csv').open(newline='') as f:self.assertEqual(len(list(csv.DictReader(f))),1)
        from compat.report_enhance import build
        from test_report_enhancement import FixtureGuard
        import sqlite3
        enhanced=self.base/'enhanced';build(out,enhanced,guard_factory=FixtureGuard)
        database=next(enhanced.glob('*.sqlite*'))
        with sqlite3.connect(database) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM observations').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT count(*) FROM findings').fetchone()[0],len(list(csv.DictReader((out/'findings.csv').open(newline='')))))

    def test_dynamic_risks_are_split_from_layout_fingerprints(self):
        from compat.structured_compare import dynamic_risks
        old={'program_headers':[{'type':'GNU_STACK','flags':6},{'type':'GNU_RELRO','memsz':64},{'type':'LOAD','align':4096}],
             'dynamic':{'tags':{}},'sections':[]}
        new={'program_headers':[{'type':'GNU_STACK','flags':7},{'type':'GNU_RELRO','memsz':32},{'type':'LOAD','align':512}],
             'dynamic':{'tags':{'FLAGS_1':[8]}},'sections':[]}
        codes={r[0] for r in dynamic_risks(old,new,page=None)}
        self.assertEqual(codes,{'EXECSTACK_ADDED','RELRO_REDUCED','PT_LOAD_ALIGNMENT_DECREASED','DYNAMIC_FLAGS_RISK'})
