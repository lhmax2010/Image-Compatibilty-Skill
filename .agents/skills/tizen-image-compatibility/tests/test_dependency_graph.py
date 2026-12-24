"""Candidate graphs from synthetic inventories, without loader claims."""
import copy
from test_framework import Environment
from compat.dependency_graph import edges,changes,impact,bounded,write

class GraphTests(Environment):
    def manifest(self):
        return self.blank()|{'collection_complete':True,'elf_objects':[
            {'path':'/app','needed':['fixture.so'],'complete':True},
            {'path':'/lib/fixture.so','soname':'fixture.so','needed':['leaf.so'],'complete':True},
            {'path':'/lib/leaf.so','soname':'leaf.so','needed':['fixture.so'],'complete':True}]}

    def test_c09_06_both_graphs_changed_missing_and_transitive_impacts_keep_assumptions(self):
        a=self.manifest();b=copy.deepcopy(a);b['elf_objects'][1]['needed']=['missing.so'];old=copy.deepcopy((a,b))
        left,right=list(edges(a)),list(edges(b));delta=list(changes(left,right,(True,True)))
        self.assertEqual({r['change'] for r in delta},{'ADDED','REMOVED'})
        self.assertIn('NOT_IN_AVAILABLE_SET',{r['reason_code'] for r in right})
        impacted=list(impact('baseline',left,{'/lib/leaf.so'}))
        self.assertEqual({r['component']:r['relation'] for r in impacted},{'/lib/fixture.so':'DIRECT','/app':'TRANSITIVE'})
        summary=write(self.output,a,b,{},self.config,None)
        self.assertEqual(len(summary['files']),4);self.assertIn('namespace',summary['assumptions']['unknown_context'])
        self.assertEqual((a,b),old)

    def test_ambiguous_soname_and_incomplete_inventory_never_imply_verified_binding(self):
        a=self.manifest();a['elf_objects'].append(dict(a['elf_objects'][1],path='/other/fixture.so'))
        selected=[r for r in edges(a) if r['consumer']=='/app']
        self.assertEqual(len(selected),2);self.assertTrue(all(r['status']=='UNKNOWN' for r in selected))
        a['collection_complete']=False;a['elf_objects'][0]['needed']=['absent.so']
        self.assertEqual(next(edges(a))['reason_code'],'PROVIDER_INVENTORY_INCOMPLETE')

    def test_relative_needed_no_guess_and_limit_visible(self):
        a=self.manifest();a['elf_objects'][0]['needed']=['relative/fixture.so']
        self.assertEqual(next(edges(a))['reason_code'],'RELATIVE_NEEDED_CONTEXT_UNKNOWN')
        rows=list(bounded(edges(a),1));self.assertEqual(rows[-1]['reason_code'],'DEPENDENCY_OBSERVATION_LIMIT')
