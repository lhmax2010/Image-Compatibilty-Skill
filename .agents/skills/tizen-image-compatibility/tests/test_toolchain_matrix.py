"""Fabricated compiler markers and candidate edges, never target execution."""
import copy,json
from test_framework import Environment
from compat.toolchain_matrix import compiler,edge_rows,write
from compat.report_io import csv_reader

class MatrixTests(Environment):
    def object(self,path,family,needed=()):
        return {'path':path,'soname':path.rsplit('/',1)[-1],'needed':list(needed),'complete':True,
            'class':'ELF32','machine':'ARM','endianness':'little','build_evidence':{'observed':[
                {'role':'compiler','family':family,'status':'OBSERVED','source':'ELF_COMMENT'}]}}
    def manifest(self):
        return self.blank()|{'collection_complete':True,'elf_objects':[
            self.object('/caller-g','GCC',['g.so','l.so']),self.object('/caller-l','CLANG',['g.so','l.so']),
            self.object('/lib/g.so','GCC'),self.object('/lib/l.so','CLANG')]}

    def test_c14_01_four_static_quadrants_count_edges_findings_and_evidence_without_runtime(self):
        a,b=self.manifest(),self.manifest();result={'findings':[{'id':'F1','component':'/lib/g.so','status':'INCOMPATIBLE'}]}
        old=copy.deepcopy((a,b,result));rows=list(edge_rows(a,b,result))
        self.assertEqual(len(rows),16);self.assertEqual({r['cell'] for r in rows},{'GCC_TO_GCC','GCC_TO_LLVM','LLVM_TO_GCC','LLVM_TO_LLVM'})
        self.assertTrue(all(r['runtime']=='NOT_VERIFIED' and r['binding_status']=='NOT_VERIFIED' for r in rows))
        self.assertTrue(any(r['related_finding_count']==1 for r in rows));write(self.output,a,b,result,self.config,None)
        with (self.output/'static-toolchain-matrix.csv').open() as f:cells=[json.loads(r['record']) for r in csv_reader(f)]
        self.assertEqual(len(cells),20);self.assertEqual(sum(r['edges'] for r in cells),16)
        self.assertEqual((a,b,result),old)

    def test_declared_labels_linker_only_conflicting_and_missing_markers_are_unknown(self):
        for observed in ([{'role':'linker','family':'LLD','status':'OBSERVED'}],
            [{'role':'compiler','family':'CLANG','status':'DECLARED'}],
            [{'role':'compiler','family':f,'status':'OBSERVED'} for f in ('GCC','CLANG')],[]):
            self.assertEqual(compiler({'build_evidence':{'observed':observed},'toolchain':'GCC'})['toolchain'],'UNKNOWN')
        a=self.manifest();a['elf_objects'][0]['build_evidence']={}
        self.assertIn('UNKNOWN',{r['cell'] for r in edge_rows(a,a,{})})

    def test_related_findings_count_is_distinct_per_cell_and_limit_visible(self):
        a=self.manifest();a['elf_objects'].append(self.object('/other-g','GCC',['g.so']))
        result={'findings':[{'id':'F1','component':'/lib/g.so'}]};write(self.output,a,a,result,self.config,None)
        with (self.output/'static-toolchain-matrix.csv').open() as f:
            cell=next(json.loads(r['record']) for r in csv_reader(f) if json.loads(r['record'])['cell']=='GCC_TO_GCC')
        self.assertEqual((cell['edges'],cell['related_findings']),(2,1))
        self.config['analysis']['max_extract_files']=1
        self.assertTrue(write(self.output,a,a,result,self.config,None)['truncated'])

    def test_finding_examples_are_bounded_but_distinct_counts_are_complete(self):
        a=self.manifest();result={'findings':[{'id':'F'+str(i),'component':'/lib/g.so'} for i in range(25)]}
        row=next(r for r in edge_rows(a,a,result) if r['provider']=='/lib/g.so')
        self.assertEqual((row['related_finding_count'],len(row['example_finding_ids'])),(25,20))
        write(self.output,a,a,result,self.config,None)
        with (self.output/'static-toolchain-matrix.csv').open() as f:
            row=next(json.loads(r['record']) for r in csv_reader(f) if json.loads(r['record'])['cell']=='GCC_TO_GCC')
        self.assertEqual(row['related_findings'],25)

    def test_limit_does_not_count_findings_from_unemitted_lookahead_edge(self):
        a=self.manifest();self.config['analysis']['max_extract_files']=1
        result={'findings':[{'id':'F1','component':'/lib/l.so'}]}
        write(self.output,a,a,result,self.config,None)
        with (self.output/'static-toolchain-matrix.csv').open() as f:cells=[json.loads(r['record']) for r in csv_reader(f)]
        self.assertEqual(sum(r['edges'] for r in cells),1)
        self.assertEqual(sum(r['related_findings'] for r in cells),0)

    def test_repository_component_mapping_preserves_existing_finding_associations(self):
        a=self.manifest();result={'repository':{'elf_pairs':[{'component':'fixture-component','baseline_object':'/lib/g.so','candidate_object':'/lib/g.so','safe_pair':True}]},
            'findings':[{'id':'F1','component':'fixture-component'}]}
        rows=[r for r in edge_rows(a,a,result) if r['provider']=='/lib/g.so']
        self.assertTrue(rows);self.assertTrue(all(r['related_finding_count']==1 for r in rows))
