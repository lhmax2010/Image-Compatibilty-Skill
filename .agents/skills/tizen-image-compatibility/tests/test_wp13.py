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
        with patch.object(self.tools,'path',return_value=None):
            row=self.run_match('_Zcandidate')
        self.assertEqual(row['review']['priority_tier'],3)
        self.assertNotIn('mangling_change',row)
