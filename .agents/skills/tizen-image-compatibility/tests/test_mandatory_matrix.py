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
