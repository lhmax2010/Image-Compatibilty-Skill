"""A fake host decoder controls collection; no target ELF is executed."""
from test_support import subprocess_timeout
import copy
import sys
from unittest.mock import patch
from test_framework import Environment
from test_elf_structure import image32


class CodegenCollectionTests(Environment):
    def test_default_worker_inheritance_is_valid_without_allowing_zero_analysis_workers(self):
        from compat.core import validate_config,InputError
        validate_config(self.config)
        self.assertEqual(self.config['codegen']['workers'],0)
        self.config['analysis']['workers']=0
        with self.assertRaises(InputError):validate_config(self.config)

    def fixture(self):
        from compat.analysis_detail import publish
        from compat.elf_struct import read_structure
        path=self.base/'fixture.elf';path.write_bytes(image32())
        geometry=read_structure(path)
        obj={'path':'/lib/fixture.so','exports':[{'name':'fixture','type':'FUNC','section':'1','value':4321,'size':8}],
             'evidence':[], 'structure':{'detail_file':publish(self.tools,'structure',geometry)},
             'symtab':{'detail_file':publish(self.tools,'symbols',{'status':'ABSENT_STRIPPED','symbols':[]})}}
        script=self.base/'decoder';script.write_text('#!'+sys.executable+'\nprint("10e0: fb91 f0f2  sdiv r0, r1, r2")\nprint("10e4: 4770  bx lr")\n')
        script.chmod(0o700)
        tool={'status':'COMPLETE','path':str(script),'version':'LLVM version 22.0.0','sha256':'a'*64}
        return path,obj,tool

    def test_function_collection_streams_verified_ranges_and_preserves_legacy_evidence(self):
        from compat.codegen import collect_functions
        from compat.analysis_detail import read_detail
        path,obj,tool=self.fixture();snapshot=copy.deepcopy(obj);original=path.read_bytes()
        with patch('compat.codegen.llvm_tool',return_value=tool):result=collect_functions(path,obj,self.tools)
        self.assertEqual(obj,snapshot);self.assertEqual(path.read_bytes(),original)
        self.assertEqual(result['counts']['functions'],1)
        self.assertEqual(result['counts']['decoded_bytes'],6)
        self.assertEqual(result['counts']['undecoded_bytes'],2)
        detail=read_detail(self.output,result['detail_file'])
        self.assertEqual(detail['functions'][0]['mode'],'THUMB')
        self.assertEqual(detail['feature_observations'][0]['feature'],'idiv')
        self.assertNotIn('disassembly',detail)
        self.assertEqual(detail['runs'][0]['argv'][-1],'<object>')
        self.assertIn('--mcpu=cortex-a53',detail['runs'][0]['argv'])
        self.assertIn('--mattr=+crypto,+crc',detail['runs'][0]['argv'])
        self.assertEqual(detail['decoder_profile_scope'],'DECODING_ONLY_NOT_TARGET_CAPABILITY')

    def test_missing_decoder_disables_function_layer_without_compatibility_credit(self):
        from compat.codegen import collect_functions
        path,obj,_=self.fixture();self.config['tools']['llvm-objdump']=False
        result=collect_functions(path,obj,self.tools)
        self.assertEqual(result['status'],'NOT_EXECUTED')
        self.assertIn('TOOL_UNAVAILABLE',result['reason_codes'])
        self.assertNotIn('detail_file',result)
        self.config['codegen']['enabled']=False
        self.assertEqual(collect_functions(path,obj,self.tools)['status'],'NOT_REQUESTED')

    def test_isa_candidate_requires_explicit_unsupported_feature_not_image_minimum(self):
        from compat.codegen import collect_functions,compare_codegen
        path,obj,tool=self.fixture()
        with patch('compat.codegen.llvm_tool',return_value=tool):obj['functions']=collect_functions(path,obj,self.tools)
        manifest={'elf_objects':[obj]};self.config['target']['isa']={}
        summary,rows=compare_codegen(manifest,manifest,self.config,self.output)
        self.assertFalse(rows);self.assertEqual(summary['target_profile']['source'],'UNKNOWN')
        self.config['target']['isa']={'idiv':False}
        summary,rows=compare_codegen(manifest,manifest,self.config,self.output)
        self.assertTrue(rows);self.assertTrue(all(r['status']=='UNKNOWN' and r['severity']=='HIGH' for r in rows))
        self.assertTrue(all(r['reason_code']=='UNSUPPORTED_ISA_CANDIDATE' for r in rows))
        self.assertTrue(all(r['guard_status']=='NOT_VERIFIED' for r in rows))

    def test_function_csv_sqlite_and_match_counts_preserve_each_observed_row(self):
        from compat.codegen import collect_functions,compare_codegen
        from compat.structured_report import write_csvs,index_object
        from compat.report_store import Store
        from compat.artifacts import reuse_integrity,ArtifactIntegrityError
        path,obj,tool=self.fixture()
        with patch('compat.codegen.llvm_tool',return_value=tool):obj['functions']=collect_functions(path,obj,self.tools)
        manifest={'elf_objects':[obj]}
        summary,_=compare_codegen(manifest,manifest,self.config,self.output)
        self.assertEqual(summary['matching'],{'MATCHED':1})
        self.assertEqual(summary['function_layer']['A'],1)
        self.assertEqual(summary['function_layer']['P'],0)
        counts=write_csvs(self.output,manifest,manifest,self.tools.artifact_integrity)
        self.assertEqual(counts['functions/baseline.csv.gz'],1)
        self.assertEqual(counts['functions/candidate.csv.gz'],1)
        self.assertEqual(counts['codegen-diff.csv.gz'],1)
        destination=self.base/'function-index';destination.mkdir();store=Store(destination,self.output,lambda:None)
        try:
            index_object(store,'baseline','runtime',obj)
            self.assertEqual(store.db.execute('SELECT count(*) FROM functions').fetchone()[0],1)
            self.assertEqual(store.db.execute('PRAGMA foreign_key_check').fetchall(),[])
        finally:store.db.close()
        reuse_integrity([self.output/'baseline-manifest.json'])
        damaged=self.output/'functions/baseline.csv.gz';damaged.write_bytes(b'bad gzip')
        with self.assertRaises(ArtifactIntegrityError):reuse_integrity([self.output/'baseline-manifest.json'])

    def test_repository_isa_observations_retain_package_pair_ownership(self):
        from compat.codegen import collect_functions,compare_codegen
        from compat.structured_compare import reconcile_repository
        path,obj,tool=self.fixture()
        with patch('compat.codegen.llvm_tool',return_value=tool):obj['functions']=collect_functions(path,obj,self.tools)
        manifest={'elf_objects':[obj]};self.config['target']['isa']={'idiv':False}
        repo={'elf_pairs':[{'component':'synthetic-pair','safe_pair':True,'baseline_object':obj['path'],'candidate_object':obj['path'],
                           'baseline_package_id':'PK-A','candidate_package_id':'PK-B'}],
              'packages':[{'id':key,'status':'UNKNOWN','finding_ids':['original']} for key in ('PK-A','PK-B')]}
        _,rows=compare_codegen(manifest,manifest,self.config,self.output,repo)
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r['component']=='synthetic-pair' and r['package_ids']==['PK-A','PK-B'] for r in rows))
        reconcile_repository(repo,rows)
        self.assertTrue(all(p['finding_ids']==['original',*[r['id'] for r in rows]] for p in repo['packages']))

    def test_tool_selection_obeys_override_and_rejects_target_machine(self):
        from compat.codegen import llvm_tool
        path,obj,_=self.fixture();path.chmod(0o700)
        self.config['tools']['llvm-objdump']=str(path)
        result=llvm_tool(self.tools)
        self.assertEqual(result['status'],'NOT_EXECUTED')
        self.assertIn('CODEGEN_TOOL_NOT_HOST_ELF',result['reason_codes'])

    def test_recognized_host_decoder_version_and_identity_are_checked_once(self):
        from compat.codegen import llvm_tool
        from compat.core import hash_file
        from pathlib import Path
        self.config['tools']['llvm-objdump']=sys.executable
        with patch.object(self.tools,'run',return_value={'returncode':0,'stdout':'LLVM version 22.1.8','stderr':''}) as run:
            first=llvm_tool(self.tools);second=llvm_tool(self.tools)
        self.assertEqual(first['status'],'COMPLETE')
        self.assertEqual(first['sha256'],hash_file(Path(sys.executable)))
        self.assertEqual(first,second);self.assertEqual(run.call_count,1)

    def test_incomplete_geometry_and_bad_debug_identity_do_not_grant_decode_coverage(self):
        from compat.codegen import collect_functions
        from compat.analysis_detail import publish
        path,obj,tool=self.fixture()
        obj['structure']['detail_file']=publish(self.tools,'structure',{'status':'PARTIAL','reason_codes':['TRUNCATED']})
        with patch('compat.codegen.llvm_tool',return_value=tool):result=collect_functions(path,obj,self.tools)
        self.assertEqual(result['status'],'PARTIAL')
        self.assertIn('FUNCTION_GEOMETRY_UNAVAILABLE',result['reason_codes'])

    def test_real_read_only_split_debug_lookup_requires_build_id_and_keeps_aliases(self):
        import shutil,subprocess
        from compat.images import Image
        from compat.elf import collect_elf
        from compat.codegen import matched_debug,function_inventory
        from compat.analysis_detail import read_detail
        if not all(shutil.which(name) for name in ('gcc','objcopy','readelf')):
            self.skipTest('Split debug identity control needs host GCC, objcopy and readelf')
        root=self.base/'root';(root/'lib').mkdir(parents=True);(root/'usr/lib/debug/lib').mkdir(parents=True)
        src=self.base/'fixture.c';src.write_text('int fixture_internal(void){return 7;}')
        binary=root/'lib/fixture.so';debug=root/'usr/lib/debug/lib/fixture.so.debug'
        subprocess.run(['gcc','-g','-shared','-fPIC','-nostdlib','-Wl,--build-id',str(src),'-o',str(binary)],check=True,capture_output=True,timeout=subprocess_timeout(30))
        subprocess.run(['objcopy','--only-keep-debug',str(binary),str(debug)],check=True,capture_output=True,timeout=subprocess_timeout(30))
        subprocess.run(['objcopy','--strip-all',str(binary)],check=True,capture_output=True,timeout=subprocess_timeout(30))
        image=Image(root,self.workspace,self.tools,'baseline');obj=collect_elf(binary,'/lib/fixture.so',self.tools,'quick')
        aliases=dict(self.tools.aliases);before=debug.read_bytes();found=matched_debug(obj,image,self.tools,'baseline')
        self.assertIsNotNone(found);self.assertEqual(found['build_id'],obj['build_id'])
        self.assertEqual(self.tools.aliases,aliases);self.assertEqual(debug.read_bytes(),before)
        detail=read_detail(self.output,obj['structure']['detail_file'])
        values=function_inventory(detail,{'status':'ABSENT_STRIPPED'},debug=found,build_id=obj['build_id'])
        self.assertEqual(values['counts']['by_source'],{'MATCHED_DEBUG_SYMTAB':1})
        self.assertIsNone(matched_debug(obj|{'build_id':'0'*40},image,self.tools,'baseline'))
