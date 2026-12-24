"""Validate the full inventory without treating a planning row as evidence."""
import ast
from pathlib import Path
import unittest


SKILL=Path(__file__).resolve().parents[1]
CHAPTERS={'C01':6,'C02':6,'C03':7,'C04':6,'C05':6,'C06':5,'C07':7,'C08':7,'C09':6,
          'C10':6,'C11':6,'C12':6,'C13':5,'C14':7,'C15':9,'X01':6,'X02':6,'X03':7}
REFERENCE_SEPARATOR=':'*2
STATES={'SUPPORTED','PARTIAL','OPTIONAL','NOT_EXECUTED','DEFERRED_POST_DEMO','BASELINE_RETAINED'}


class MatrixTests(unittest.TestCase):
    def test_all_ids_levels_and_real_test_references(self):
        source=(SKILL/'references/mandatory_v1.1_matrix.md').read_text()
        rows=[tuple(cell.strip() for cell in line.strip('|').split('|'))
              for line in source.splitlines() if line.startswith(('| C','| X'))]
        expected={f'{chapter}-{n:02d}' for chapter,count in CHAPTERS.items() for n in range(1,count+1)}
        self.assertEqual(len(rows),114)
        self.assertEqual({r[0] for r in rows},expected)
        for ident,level,state,code,test,reason in rows:
            with self.subTest(ident=ident):
                self.assertIn(level,('M','CM'));self.assertIn(state,STATES);self.assertTrue(reason)
                if state in ('SUPPORTED','PARTIAL','OPTIONAL'):
                    self.assertNotEqual(code,'-');self.assertNotEqual(test,'-')
                if code!='-':self.assertTrue((SKILL/code).is_file(),code)
                if test!='-':
                    filename,qualified=test.split(REFERENCE_SEPARATOR)
                    tree=ast.parse((SKILL/filename).read_text())
                    cls,method=qualified.split('.')
                    matches=[node for node in tree.body if isinstance(node,ast.ClassDef) and node.name==cls]
                    self.assertEqual(len(matches),1,test)
                    self.assertIn(method,{node.name for node in matches[0].body if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef))})
                if state=='NOT_EXECUTED':self.assertIn('PENDING_TIER1',reason)
                if state=='DEFERRED_POST_DEMO':self.assertIn('ADDENDUM_A_TIER2',reason)

    def test_tier2_priorities_and_new_exchange_controls_are_explicit(self):
        rows={line.split('|')[1].strip():line for line in (SKILL/'references/mandatory_v1.1_matrix.md').read_text().splitlines()
              if line.startswith(('| C','| X'))}
        tier2=('C01-04','C02-01','C02-03','C02-04','C02-05','C03-03','C03-05','C03-06',
               'C04-02','C04-03','C04-04','C05-04','C05-05','C07-01','C07-03','C07-05','C07-06','C07-07',
               'C08-01','C08-07','C09-04','C09-05','C09-06','C11-06','C12-04','C12-05','C12-06',
               'C14-01','C14-06','C15-05','X01-01','X01-02','X01-03','X01-06','X02-03','X02-05')
        implemented={'X01-01','X01-02','X01-03','C02-01','C02-04','C09-04','C12-04','C12-05','C12-06','C09-05','X02-03','C08-07'}
        group_a={'C04-02','C04-03','C04-04','C07-01','C07-03','C07-05'}
        group_b={'X01-06':'tests/test_external_referral.py','X02-05':'tests/test_exception_review.py','C07-07':'tests/test_symbol_views.py','C05-04':'tests/test_resource_levels.py','C03-03':'tests/test_filesystem_metadata.py','C09-06':'tests/test_dependency_graph.py','C02-03':'tests/test_rpm_contracts.py','C03-05':'tests/test_nonelf_views.py','C14-01':'tests/test_toolchain_matrix.py'}
        for ident in tier2:
            if ident in group_b:
                self.assertIn('| PARTIAL |',rows[ident],ident)
                self.assertIn(group_b[ident],rows[ident],ident)
            elif ident in group_a:
                self.assertIn('| PARTIAL |',rows[ident],ident)
                self.assertIn('tests/test_wp18_c04.py' if ident.startswith('C04-') else 'tests/test_wp18_c07.py',rows[ident],ident)
            elif ident in implemented:
                self.assertIn('| PARTIAL |',rows[ident],ident)
                self.assertIn('tests/test_wp17_waivers.py' if ident in ('X02-03','C08-07') else 'tests/test_wp17_groups.py' if ident.startswith('X01-') else 'tests/test_wp17_functions.py' if ident.startswith('C12-') else 'tests/test_wp17_dlopen.py' if ident=='C09-05' else 'tests/test_wp17_packages.py',rows[ident],ident)
            else:self.assertIn('DEFERRED_POST_DEMO',rows[ident],ident)
        for ident in ('C15-01','C15-03','C15-04','C15-07','C15-08','C15-09','X02-06'):
            self.assertIn('tests/test_plan_exchange.py',rows[ident])
        self.assertIn('Static ar inventory; compressed module extension deferred.',rows['C04-06'])
