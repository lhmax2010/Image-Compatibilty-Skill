from test_wp5 import ReplayFixture
from test_static_fixes import elf
from compat.image_verdicts import boot_parts, export_coverage


class ReportTests(ReplayFixture):
    def test_t_coverage_two_ways(self):
        coverage = export_coverage([elf(p,sha256='a'*64,export_inventory_complete=False) for p in ('/a','/b')])
        self.assertEqual(coverage['paths'],dict(complete=0,applicable=2))
        self.assertEqual(coverage['unique_content']['applicable'],1)
        self.assertEqual(coverage['unique_content']['top_gap_path_counts_by_reason'],{'OBJECT_INCOMPLETE':[2]})

    def test_t_boot_scope(self):
        m = self.manifest(elf('/modules/a.ko'),elf('/hal/b'))
        m['filesystem'] = [{'path':'/modules'},{'path':'/hal'}]
        self.assertEqual(boot_parts(m)['modules']['elf_paths'],1)
        self.assertEqual(boot_parts(m)['hal']['installed_rpm'],'NOT_APPLICABLE')
        m['filesystem'].append({'path':'/usr/bin'})
        self.assertIsNone(boot_parts(m))
