"""Demangler admission and coverage using synthetic executable tools."""
import copy
import json
import os
from unittest.mock import patch

from test_framework import Environment
from test_static_fixes import elf, symbol
from compat.core import Tools
from compat.review_priority import demangle, prioritize, select_demangler
from compat.provenance import provenance
from compat.report import build_results, generate


OLD = '_ZN4demo3BoxC1IiLi0EEEOT_'
NEW = '_ZN4demo3BoxC1IiTnNSt9enable_ifIXsr3std7is_sameIT_iEE5valueEiE4typeELi0EEEOS3_'


class DemanglerTests(Environment):
    def setUp(self):
        super().setUp()
        admission=patch('compat.review_priority._host_demangler_elf',return_value=True)
        admission.start();self.addCleanup(admission.stop)
        directories=patch('glob.glob',return_value=[])
        directories.start();self.addCleanup(directories.stop)
        # Primary-only fixtures must not acquire a decoder from the host PATH.
        # Per-name fallback itself has separate explicit two-tool fixtures.
        self.config['tools']['demangler_fallback']=False

    def fake(self, name, llvm, decode_old=True):
        path = self.base/name
        version='16.0.0' if name.endswith('-16') else '22.0.0'
        labels = {OLD:'demo::Box::Box<int, 0>(int&&)'} if decode_old else {}
        if llvm:
            labels[NEW] = labels[OLD]
        path.write_text('#!/usr/bin/python3\n' +
                        'import sys\n' +
                        'labels = '+repr(labels)+'\n' +
                        'if "--version" in sys.argv:\n    print('+repr('LLVM version '+version)+')\n'
                        'else:\n    for line in sys.stdin:\n        name = line.rstrip("\\n")\n        print(labels.get(name,name))\n')
        path.chmod(0o755)
        return str(path)

    def run_priority(self, binary):
        config=copy.deepcopy(self.tools.config)
        config['tools']['demangler']=binary
        tools=Tools(self.base/'report',config)
        rows=[dict(id='stable',component='/sample',status='INCOMPATIBLE',reason_code='EXPORT_REMOVED',
                   baseline=dict(name=OLD),review=dict(symbol=OLD,package='sample',group_review_id='group')),
              dict(id='plain',component='/sample',status='INCOMPATIBLE',reason_code='EXPORT_REMOVED',
                   baseline=dict(name='plain_c'))]
        a=dict(packages=[dict(name='sample-devel')])
        b=dict(elf_objects=[elf('/sample',exports=[symbol(NEW)])])
        priority=prioritize(rows,a,b,[],tools,self.base)
        self.assertEqual(rows[0]['id'],'stable')
        self.assertEqual(rows[0]['status'],'INCOMPATIBLE')
        self.assertEqual(rows[0]['reason_code'],'EXPORT_REMOVED')
        return rows,priority,tools

    def test_unchanged_candidate_count_and_note(self):
        rows,info,tools=self.run_priority(self.fake('gnu',False))
        self.assertEqual(info['demangler']['undemangled_names'],1)
        self.assertEqual(info['demangler']['undemangled_candidate_names'],1)
        self.assertEqual(info['demangler']['undemangled_removed_names'],0)
        self.assertIn('1 names could not be demangled',info['coverage_note'])
        self.assertIn('Install llvm-cxxfilt for full coverage.',info['coverage_note'])
        self.assertNotIn('mangling_change',rows[0])
        self.assertIn('LLVM version 22.0.0',info['priority_note'])
        rows,info,tools=self.run_priority(self.fake('raw',False,decode_old=False))
        self.assertEqual(info['demangler']['undemangled_names'],2)
        self.assertEqual(info['demangler']['undemangled_candidate_names'],1)
        self.assertEqual(info['demangler']['undemangled_removed_names'],1)
        self.assertEqual(rows[0]['review']['priority_tier'],3)

    def test_llvm_match_and_unchanged_removed_count(self):
        rows,info,tools=self.run_priority(self.fake('llvm',True))
        self.assertIsNone(info['coverage_note'])
        self.assertEqual(info['demangler']['undemangled_names'],0)
        self.assertEqual(rows[0]['mangling_change']['match'],'exact')
        self.assertEqual(rows[0]['review']['priority_tier'],2)
        self.assertEqual(rows[0]['mangling_change']['candidate_exports'],[NEW])
        decoded,note=demangle({OLD,NEW,'_Zunknown'},tools,self.base)
        self.assertEqual(tools.review_demangler['undemangled_names'],1)
        self.assertIn('1 names could not be demangled',note)

    def test_primary_only_fixture_does_not_scan_ambient_fallbacks(self):
        binary=self.fake('gnu',False)
        with patch('compat.review_priority.os.get_exec_path',side_effect=AssertionError('Ambient tool discovery')):
            _,info,_=self.run_priority(binary)
        self.assertEqual(info['demangler']['undemangled_names'],1)
        self.assertIsNone(info['demangler']['fallback']['path'])

    def test_selection_order_numbered_variants_and_override(self):
        config=copy.deepcopy(self.tools.config)
        config['tools']={}
        tools=Tools(self.base/'report',config)
        gnu=self.fake('c++filt',False)
        older=self.fake('llvm-cxxfilt-16',True)
        newer=self.fake('llvm-cxxfilt-22',True)
        with patch.dict(os.environ,{'PATH':str(self.base)}):
            self.assertEqual(select_demangler(tools),newer)
            unversioned=self.fake('llvm-cxxfilt',True)
            self.assertEqual(select_demangler(tools),unversioned)
            config['tools']['c++filt']=gnu
            self.assertEqual(select_demangler(tools),gnu)
            config['tools']['demangler']=older
            self.assertEqual(select_demangler(tools),older)
            config['tools']['demangler']=False
            self.assertIsNone(select_demangler(tools))
            config['tools']={}
            for name in ('llvm-cxxfilt','llvm-cxxfilt-16','llvm-cxxfilt-22'):
                (self.base/name).unlink()
            self.assertEqual(select_demangler(tools),gnu)

    def test_provenance_and_both_human_surfaces(self):
        config=copy.deepcopy(self.tools.config)
        config['tools']['demangler']=self.fake('llvm',True)
        tools=Tools(self.base/'report',config)
        a=self.blank()|dict(elf_objects=[elf('/sample',exports=[symbol(OLD)])])
        b=self.blank()|dict(elf_objects=[elf('/sample',exports=[symbol(NEW)])])
        result=build_results(a,b,[],[],[],config)
        result['scope']='RUNTIME_ROOTFS'
        result['provenance']=provenance('synthetic',{},config,tools)
        generate(tools.output,a,b,result,config,tools=tools,objective='STATIC_REPORT')
        from compat.run_summary import save
        save(tools.output,result['run_summary'])
        summary=json.loads((tools.output/'run-summary.json').read_text())
        self.assertEqual(summary['provenance']['demangler']['path'],config['tools']['demangler'])
        self.assertEqual(summary['provenance']['demangler']['version'],['LLVM version 22.0.0'])
        self.assertIn('Demangler:',(tools.output/'summary.md').read_text())
        self.assertIn('Demangler:',(tools.output/'index.html').read_text())
