"""Synthetic maintenance regressions, independent of product names."""
import copy
from unittest.mock import patch

from test_framework import Environment
from test_static_fixes import elf, symbol
from compat.review_priority import prioritize, template_key


class ManglingTests(Environment):
    def run_match(self, replacement, decoded=None):
        old = '_ZN4demo3BoxC1IiLi0EEEOT_'
        rows = [dict(id='stable', component='/sample', status='INCOMPATIBLE', reason_code='EXPORT_REMOVED',
                     baseline=dict(name=old),
                     review=dict(symbol=old,package='sample',group_review_id='group'))]
        before = copy.deepcopy(rows[0])
        a = dict(packages=[dict(name='sample-devel')])
        b = dict(elf_objects=[elf('/sample',exports=[symbol(replacement)])])
        if decoded is None:
            prioritize(rows,a,b,[],self.tools,self.base)
        else:
            with patch('compat.review_priority.demangle', return_value=(decoded,None)):
                prioritize(rows,a,b,[],None,self.base)
        for key in ('id','status','reason_code'):
            self.assertEqual(rows[0][key],before[key])
        return rows[0]

    def test_constrained_constructor_encodings(self):
        row = self.run_match('_ZN4demo3BoxC1IiLl0EEEOT_')
        self.assertEqual(row['mangling_change']['match'],'template_args')
        self.assertEqual(row['mangling_change']['candidate_exports'],['_ZN4demo3BoxC1IiLl0EEEOT_'])
        self.assertEqual(row['review']['priority_tier'],2)
        # Constrained-template spelling produced by a newer demangler.
        candidate = '_ZN4demo3BoxC1IiTnNSt9enable_ifIXsr3std7is_sameIT_iEE5valueEiE4typeELi0EEEOS3_'
        labels = {'_ZN4demo3BoxC1IiLi0EEEOT_':'demo::Box::Box<int, 0>(int&&)',
                  candidate:'demo::Box::Box<int, (std::enable_if<std::is_same<int, int>::value, int>::type)0>(int&&)'}
        observed = self.run_match(candidate, labels)
        self.assertEqual(observed['mangling_change']['match'],'template_args')
        self.assertEqual(observed['review']['priority_tier'],2)

    def test_overloads_and_class_templates_are_preserved(self):
        labels = {'_ZN4demo3BoxC1IiLi0EEEOT_':'demo::Box<int>::Box<long, 0>(long&&) const &',
                  '_Zcandidate':'demo::Box<int>::Box<long, 1>(int&&) const &'}
        row = self.run_match('_Zcandidate',labels)
        self.assertNotIn('mangling_change',row)
        key=template_key
        self.assertEqual(key('demo::Box<int>::Box<long, tag<int> >(long&&) const &'),
                         'demo::Box<int>::Box(long&&) const &')
        self.assertNotEqual(key('demo::Box<int>::Box<long>(int&&)'),
                            key('demo::Box<long>::Box<long>(int&&)'))
        self.assertIsNone(key('demo::plain(int)'))

    def test_exact_match_and_missing_demangler(self):
        labels = {'_ZN4demo3BoxC1IiLi0EEEOT_':'demo::Box::Box<int, 0>(int&&)',
                  '_Zcandidate':'demo::Box::Box<int, 0>(int&&)'}
        self.assertEqual(self.run_match('_Zcandidate',labels)['mangling_change']['match'],'exact')
        # Absence covers standard absolute discovery too, independently of the host.
        with patch.object(self.tools,'path',return_value=None),patch('compat.review_priority._demangler_discovery_paths',return_value=[]):
            row=self.run_match('_Zcandidate')
        self.assertEqual(row['review']['priority_tier'],3)
        self.assertNotIn('mangling_change',row)


STATIC = """ELF Header:
  Class: ELF64
  Data: 2's complement, little endian
  Type: EXEC (Executable file)
  Machine: Advanced Micro Devices X86-64
  Number of section headers: 2
  Number of program headers: 1
Section Headers:
  [ 0] NULL 0000000000000000 000000 000000 00 0 0 0
  [ 1] .text PROGBITS 0000000000400100 000100 000004 00 AX 0 0 1
Program Headers:
  LOAD 0x000000 0x0000000000400000 0x0000000000400000 0x000104 0x000104 R E 0x1000
"""


class StaticTests(Environment):
    def collect_text(self,text,**changes):
        from compat.elf import collect_elf
        path=self.base/'fixture';path.write_bytes(bytes(1024))
        result=dict(returncode=0,stdout=text,stderr='',error='',stdout_truncated=False,
                    stderr_truncated=False,stdout_evidence='evidence/out.txt',stderr_evidence='evidence/err.txt')
        with patch.object(self.tools,'path',return_value='/synthetic/readelf'),              patch.object(self.tools,'run',return_value=result|changes):
            return collect_elf(path,'/fixture',self.tools,'static')

    def test_static_export_applicability_and_replay_evidence(self):
        from compat.elf import static_exports_from_evidence
        from compat.run_summary import rootfs_counts
        obj=self.collect_text(STATIC)
        self.assertEqual(obj['export_inventory_status'],'NOT_APPLICABLE')
        self.assertEqual(obj['export_inventory_reason_code'],'STATIC_EXECUTABLE')
        from compat.rootfs_symbols import export_rootfs_symbols
        import csv
        report = dict(package_results=[], findings=[], symbol_differences_mode='all')
        export_rootfs_symbols(self.base, {'elf_objects':[obj]}, {'elf_objects':[obj]}, report, self.tools.config)
        with (self.base/'elf-symbol-summary.csv').open() as stream:
            detail = next(csv.DictReader(stream))
        self.assertEqual(detail['baseline_role'],'STATIC_EXECUTABLE')
        self.assertEqual(detail['candidate_role'],'STATIC_EXECUTABLE')
        self.assertNotIn('DYNSYM_ROWS_INCONSISTENT',obj['export_inventory_diagnostics'])
        old=self.collect_text(STATIC)
        old.update(export_inventory_status='UNKNOWN',export_inventory_reason_code='DYNSYM_ROWS_INCONSISTENT')
        (self.base/'evidence').mkdir()
        (self.base/'evidence/out.txt').write_text(STATIC)
        old['export_inventory_evidence']=['evidence/out.txt']
        static_exports_from_evidence({'elf_objects':[old]},self.base)
        self.assertEqual(old['export_inventory_status'],'NOT_APPLICABLE')
        self.assertEqual(rootfs_counts({'elf_objects':[old]})['export_objects_applicable'],0)

    def test_dynamic_and_incomplete_evidence_remains_unknown(self):
        for text in [STATIC.replace('EXEC (Executable file)','DYN (Shared object file)'),
                     STATIC+'\nDynamic section at offset 0x100 contains 0 entries:\n',
                     STATIC+"\nSymbol table '.dynsym' contains 2 entries:\n 0: 0000 0 NOTYPE LOCAL DEFAULT UND\n\n",
                     STATIC.replace('Number of program headers: 1','Number of program headers: 2'),
                     STATIC.replace('LOAD 0x','DYNAMIC 0x')]:
            with self.subTest(text=text):
                obj=self.collect_text(text)
                self.assertNotEqual(obj['export_inventory_status'],'NOT_APPLICABLE')
        self.assertNotEqual(self.collect_text(STATIC,stdout_truncated=True)['export_inventory_status'],'NOT_APPLICABLE')
        self.assertNotEqual(self.collect_text(STATIC,stderr='warning')['export_inventory_status'],'NOT_APPLICABLE')
