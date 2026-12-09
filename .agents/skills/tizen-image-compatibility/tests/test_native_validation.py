"""Real host-only sandbox/kit integration; no image or target program executes."""
from test_support import subprocess_timeout
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest

from test_framework import Environment,SKILL
from compat.core import hash_file


class ReferenceCounterTests(Environment):
    def test_g9_reference_reads_aggregates_or_streams_legacy_csv_without_names(self):
        from vd_validate import reference_counts
        root=self.base/'reference';root.mkdir()
        (root/'run-summary.json').write_text(json.dumps({'schema':'tizen-compat-summary/1'}))
        (root/'findings.csv').write_text('status,reason_code,component\nINCOMPATIBLE,EXPORT_REMOVED,private_fixture\nUNKNOWN,EXPORT_NOT_OBSERVED,private_fixture\n')
        counts,proof=reference_counts(root)
        self.assertEqual(counts,{'EXPORT_REMOVED':1})
        self.assertEqual(proof['findings_sha256'],hash_file(root/'findings.csv'))
        self.assertNotIn('private_fixture',json.dumps((counts,proof)))
        (root/'run-summary.json').write_text(json.dumps({'schema':'tizen-compat-summary/1','incompatible_by_reason':{'EXPORT_REMOVED':2}}))
        self.assertEqual(reference_counts(root)[0],{'EXPORT_REMOVED':2})


@unittest.skipUnless(all(shutil.which(x) for x in ('gcc','bwrap','readelf')), 'Host-only kit integration needs GCC, bubblewrap and readelf')
class NativeKitTests(Environment):
    def test_real_host_vdfs_metadata_loss_preserves_listing_and_scope(self):
        # A reviewed host fixture performs actual sandbox I/O. No target ELF runs.
        from compat.assembly import prepare_assembled,resume
        bootstrap=self.base/'bootstrap';(bootstrap/'bin').mkdir(parents=True)
        source=self.base/'loss.c';source.write_text(r'''
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
int main(int argc,char**argv){
 if(argc==1){puts("vdfs tool version : 1.70-fixture");return 122;}
 if(argc==3&&!strcmp(argv[1],"--list")){puts("Regular files: 1\nTotal regular file bytes: 8");return 0;}
 if(argc!=4||strcmp(argv[1],"-o"))return 2;
 char p[4096];if(mkdir(argv[2],0700))return 3;
 snprintf(p,sizeof p,"%s/etc",argv[2]);if(mkdir(p,0700))return 4;
 snprintf(p,sizeof p,"%s/etc/config",argv[2]);FILE*f=fopen(p,"w");if(!f)return 5;fputs("fixture\n",f);fclose(f);
 fprintf(stderr,"[VDFS-ERROR]: cannot set xattr security.SMACK64 for file %s (err:1)\n",p);return 255;
}
''')
        binary=bootstrap/'bin/extract-fixture'
        compiled=subprocess.run(['gcc','-static',str(source),'-o',str(binary)],capture_output=True,timeout=subprocess_timeout(60))
        if compiled.returncode:self.skipTest('Host static C runtime unavailable for isolated synthetic extractor')
        images=self.base/'images';images.mkdir();data=bytearray(8192);data[1024:1032]=b'VDFS0004';image=images/'system.img';image.write_bytes(data)
        before=hash_file(image)
        self.config['preparation'].update(system_partition='system.img',trusted_extractor={
            'enabled':True,'root':str(bootstrap),'formats':{'vdfs':{
                'program':'/bin/extract-fixture','args':['-o','{output}','{input}'],'preserves_mode':False,
                'listing':{'program':'/bin/extract-fixture','args':['--list','{input}'],'parser':'vdfs-info'}}}})
        output=self.base/'prepared';record=prepare_assembled(images,output,self.tools)
        self.assertEqual(record['status'],'READY');part=record['partitions'][0]
        self.assertEqual(part['status'],'EXTRACTED_WITH_METADATA_LOSS')
        self.assertEqual(part['extractor']['exit_code'],255)
        self.assertEqual(part['extractor']['version_status'],'VERSION_UNPARSED')
        self.assertTrue(part['extractor']['listing']['inventory_match'])
        self.assertTrue(part['extractor']['writable_copy']['deleted'])
        self.assertEqual(record['coverage']['evidence_scope']['smack'],'NOT_RESTORED')
        self.assertEqual(resume(images,output,self.tools)['metadata_loss']['security_xattrs_unset'],1)
        self.assertEqual((output/'rootfs/etc/config').read_text(),'fixture\n');self.assertEqual(hash_file(image),before)
        self.assertEqual(sorted(p.name for p in bootstrap.iterdir()),['bin'])

    def fixture(self):
        workspace=self.base/'server-workspace';workspace.mkdir()
        bootstrap=self.base/'bootstrap'
        for name in ('bin','tmp','proc','dev','fixtures'):(bootstrap/name).mkdir(parents=True,exist_ok=True)
        source=self.base/'extract.c'
        source.write_text(r'''
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <sys/stat.h>
static void directory(const char *root,const char *name){char p[4096];snprintf(p,sizeof p,"%s/%s",root,name);if(mkdir(p,0755)!=0)exit(20);}
static void text(const char *root,const char *name,const char *value){char p[4096];snprintf(p,sizeof p,"%s/%s",root,name);FILE*f=fopen(p,"w");if(!f)exit(21);fputs(value,f);fclose(f);}
static void mode(const char *root,const char *name,int value){char p[4096];snprintf(p,sizeof p,"%s/%s",root,name);if(chmod(p,value)!=0)exit(24);}
static void copy(const char *root,const char *name,const char *file){char p[4096],buf[16384];size_t n;snprintf(p,sizeof p,"%s/%s",root,name);FILE*i=fopen(file,"rb"),*o=fopen(p,"wb");if(!i||!o)exit(22);while((n=fread(buf,1,sizeof buf,i)))if(fwrite(buf,1,n,o)!=n)exit(23);fclose(i);fclose(o);}
int main(int argc,char**argv){
 FILE*escape=fopen("/unexpected-write","w");if(escape){fclose(escape);return 90;}
 if(argc==2&&!strcmp(argv[1],"--version")){puts("Synthetic host extractor 1");return 0;}
 if(argc!=4||strcmp(argv[1],"--extract"))return 2;
 FILE*in=fopen(argv[3],"r+");if(!in)return 3;int kind=fgetc(in);rewind(in);fputc(kind,in);fclose(in);
 if(kind=='f'){fprintf(stderr,"cannot open \"/outside/private input.img\"\n");return 7;}
 const char*root=argv[2];if(mkdir(root,0755)!=0)return 4;directory(root,"etc");
 if(kind=='s'){directory(root,"lib");copy(root,"lib/consumer.so","/fixtures/consumer.so");
 text(root,"etc/fstab","PARTLABEL=product.img /usr/product vdfs ro 0 0\nPARTLABEL=data.img /opt vdfs ro 0 0\n");text(root,"etc/os-release","ID=synthetic\n");}
 else if(kind=='p')text(root,"etc/product","fixture\n");
 else {directory(root,"lib");copy(root,"lib/provider.so","/fixtures/provider.so");text(root,"etc/data","fixture\n");}
 text(root,"etc/mode-none","fixture");text(root,"etc/mode-write","fixture");directory(root,"private");text(root,"private/entry","fixture");
 mode(root,"etc/mode-none",0);mode(root,"etc/mode-write",0200);mode(root,"private",0);return 0;
}
''')
        binary=bootstrap/'bin/extract-fixture'
        compiled=subprocess.run(['gcc','-static',str(source),'-o',str(binary)],capture_output=True,timeout=subprocess_timeout(60))
        if compiled.returncode:self.skipTest('Host static C runtime unavailable for isolated synthetic extractor')
        # All compiled fixtures are host ELF. Only the reviewed extractor above is executed.
        provider=self.base/'provider.c';provider.write_text('int fixture_api(void){return 4;}')
        consumer=self.base/'consumer.c';consumer.write_text('extern int fixture_api(void);int fixture_client(void){return fixture_api();}')
        subprocess.run(['gcc','-shared','-nostdlib','-Wl,-soname,provider.so',str(provider),'-o',str(bootstrap/'fixtures/provider.so')],check=True,capture_output=True,timeout=subprocess_timeout(30))
        subprocess.run(['gcc','-shared','-nostdlib','-Wl,-soname,consumer.so',str(consumer),'-L'+str(bootstrap/'fixtures'),'-Wl,--no-as-needed','-l:provider.so','-o',str(bootstrap/'fixtures/consumer.so')],check=True,capture_output=True,timeout=subprocess_timeout(30))
        images=self.base/'images';images.mkdir()
        for name,marker in (('system.img',b's'),('product.img',b'p'),('data.img',b'd')):
            data=bytearray(8192);data[:1]=marker;data[1024:1032]=b'VDFS0004';(images/name).write_bytes(data)
        config=self.base/'preparation.json';config.write_text(json.dumps({'formats':{
            'vdfs':{'program':'/bin/extract-fixture','args':['--extract','{output}','{input}']}}}))
        return workspace,bootstrap,images,config

    def invoke(self,workspace,bootstrap,images,config,work,extra=()):
        return subprocess.run(['bash',str(SKILL/'scripts/wp15_vd_validate.sh'),'--tool',str(SKILL),
            '--workspace',str(workspace),'--work',str(work),'--gcc-bootstrap',str(bootstrap),
            '--llvm-bootstrap',str(bootstrap),'--gcc-images',str(images),'--llvm-images',str(images),
            '--system-partition','system.img','--preparation-config',str(config),*extra],
            capture_output=True,text=True,timeout=subprocess_timeout(180),env=os.environ|{'PYTHONDONTWRITEBYTECODE':'1'})

    def test_real_host_extractor_kit_two_scopes_and_hash_checked_resume(self):
        workspace,bootstrap,images,config=self.fixture();work=workspace/'.local-work/native'
        originals={p.name:hash_file(p) for p in images.iterdir()}
        result=self.invoke(workspace,bootstrap,images,config,work)
        self.assertIn(result.returncode,(0,1,3),result.stderr)
        self.assertTrue((work/'validation-summary.json').is_file(),result.stdout+result.stderr+' '+
            '\n'.join(p.read_text()[-3000:] for p in (work/'logs').glob('validation-error-*.log')))
        evidence=json.loads((work/'validation-summary.json').read_text())
        comparisons=evidence['comparisons']
        self.assertEqual(set(comparisons),{'SYSTEM_ONLY','SYSTEM_PRODUCT_DATA'})
        for scope in comparisons.values():
            self.assertEqual(scope['report_status'],'COMPLETE')
            self.assertIn('by_kind',scope['requirements']);self.assertIn('by_reason',scope['requirements'])
            self.assertIn('ALSO_UNSATISFIED_IN_BASELINE',scope['requirements']['by_reason'])
            self.assertEqual(scope['unique_content_export_coverage_percent'],{'baseline':100.0,'candidate':100.0})
            self.assertEqual(scope['requested_checks']['export_inventory'],'COMPLETE')
            self.assertEqual(scope['requested_checks']['collectors'],'COMPLETE')
            self.assertEqual(scope['malformed_elf_files'],{'baseline':0,'candidate':0})
        self.assertEqual(comparisons['SYSTEM_ONLY']['elf_counts'],{'baseline':1,'candidate':1})
        self.assertEqual(comparisons['SYSTEM_PRODUCT_DATA']['elf_counts'],{'baseline':2,'candidate':2})
        def total(scope,key):return sum(c.get(key,0) for c in scope['requirements']['by_kind'].values())
        self.assertGreater(total(comparisons['SYSTEM_PRODUCT_DATA'],'satisfied'),total(comparisons['SYSTEM_ONLY'],'satisfied'))
        self.assertGreater(total(comparisons['SYSTEM_ONLY'],'unknown'),total(comparisons['SYSTEM_PRODUCT_DATA'],'unknown'))
        self.assertNotIn(str(self.base),result.stdout+result.stderr)
        self.assertNotIn('provider.so',result.stdout+result.stderr)
        self.assertNotIn('fixture_api',result.stdout+result.stderr)
        self.assertEqual(originals,{p.name:hash_file(p) for p in images.iterdir()})
        prepared=work/'baseline-assembled/extraction-manifest.json';before=hash_file(prepared)
        reference=self.base/'reference';shutil.copytree(work/'report-system',reference)
        reference_hashes={str(p.relative_to(reference)):hash_file(p) for p in reference.rglob('*') if p.is_file()}
        second=self.invoke(workspace,bootstrap,images,config,work,extra=('--reference-system-report',str(reference)))
        self.assertEqual(second.returncode,result.returncode,second.stdout+second.stderr)
        self.assertIn('"reused": true',second.stdout);self.assertEqual(before,hash_file(prepared))
        delta=json.loads((work/'validation-summary.json').read_text())['comparisons']['SYSTEM_ONLY']['incompatible_reason_delta']
        self.assertEqual(delta['component_attribution'],'VERIFIED')
        self.assertEqual(delta['finding_transitions']['no_longer_incompatible']['count'],0)
        self.assertEqual(reference_hashes,{str(p.relative_to(reference)):hash_file(p) for p in reference.rglob('*') if p.is_file()})
        (images/'data.img').write_bytes(b'changed')
        denied=self.invoke(workspace,bootstrap,images,config,work)
        self.assertEqual(denied.returncode,3)
        self.assertNotIn(str(self.base),denied.stdout+denied.stderr)

    def test_outside_and_symlink_work_are_refused_before_any_output(self):
        workspace,bootstrap,images,config=self.fixture()
        outside=self.base/'outside'
        result=self.invoke(workspace,bootstrap,images,config,outside)
        self.assertEqual(result.returncode,3);self.assertFalse(outside.exists())
        local=workspace/'.local-work';local.mkdir();(local/'escape').symlink_to(self.base)
        result=self.invoke(workspace,bootstrap,images,config,local/'escape/new')
        self.assertEqual(result.returncode,3);self.assertFalse((self.base/'new').exists())
        occupied=local/'occupied';occupied.mkdir();(occupied/'kit-state.json').write_text('{}')
        outside_logs=self.base/'outside-logs';outside_logs.mkdir();(occupied/'logs').symlink_to(outside_logs)
        result=self.invoke(workspace,bootstrap,images,config,occupied)
        self.assertEqual(result.returncode,3);self.assertEqual(list(outside_logs.iterdir()),[])

    def test_two_partition_bootstrap_without_tmp_and_unavailable_reference(self):
        workspace,bootstrap,images,config=self.fixture();work=workspace/'.local-work/two-partitions'
        for name in ('tmp','proc','dev'):(bootstrap/name).rmdir()
        (images/'product.img').unlink()
        (images/'system.img').rename(images/'pltf_t.img')
        (images/'data.img').rename(images/'do_not_use.img')
        layout=self.base/'layout.json';layout.write_text(json.dumps({'do_not_use.img':'/opt','prd_t.img':'/usr/product'}))
        reference=self.base/'broken-reference';reference.mkdir();(reference/'run-summary.json').write_text('{')
        result=self.invoke(workspace,bootstrap,images,config,work,['--system-partition','pltf_t.img',
            '--partition-layout',str(layout),'--reference-system-report',str(reference)])
        self.assertTrue((work/'validation-summary.json').is_file(),result.stdout+result.stderr+'\n'.join(
            p.read_text()[-4000:] for p in (work/'logs').glob('validation-error-*.log')))
        summary=json.loads((work/'validation-summary.json').read_text())
        self.assertEqual(summary['reference_status'],'UNAVAILABLE')
        self.assertIn('"extraction_status": "NOT_PROVIDED"',result.stdout)
        self.assertTrue(all(not (bootstrap/name).exists() for name in ('tmp','proc','dev')))
        for side in ('baseline','candidate'):
            record=json.loads((work/(side+'-assembled/extraction-manifest.json')).read_text())
            self.assertEqual(record['status'],'READY');self.assertTrue(record['coverage']['complete'])
            self.assertEqual(record['coverage']['optional_partitions_not_provided'],['prd_t.img'])
            mounts=record['layout_provenance']['mounts'];opt=next(m for m in mounts if m['mount_point']=='/opt')
            self.assertEqual(opt['source'],'OPERATOR_DECLARED');self.assertFalse(opt['image_proven'])
            self.assertEqual(opt['layout_file_sha256'],hash_file(layout))
            from compat.preparation import METADATA
            metadata=json.loads((work/(side+'-assembled')/METADATA).read_text())
            self.assertEqual(metadata['/etc/mode-none']['mode'],'0o0')
            self.assertEqual(metadata['/etc/mode-write']['mode'],'0o200')
        for scope in ('SYSTEM_ONLY','SYSTEM_PRODUCT_DATA'):
            self.assertEqual(summary['comparisons'][scope]['report_status'],'COMPLETE')
            report=work/('report-system' if scope=='SYSTEM_ONLY' else 'report-assembled')/'run-summary.json'
            value=json.loads(report.read_text())
            self.assertIn('not proven from the image',value['layout_provenance']['baseline']['notice'])
        receipt=json.loads((work/'validation-receipt.json').read_text())
        self.assertEqual(receipt['exit_code'],result.returncode)
        self.assertEqual(receipt['stage_reached'],'FINALIZE');self.assertEqual(receipt['reference_status'],'UNAVAILABLE')
        self.assertIn('validation_receipt receipts/',result.stdout)

    def test_extractor_failure_log_has_sanitized_stderr_stage_and_receipt(self):
        workspace,bootstrap,images,config=self.fixture();work=workspace/'.local-work/failing-extractor'
        path=images/'data.img';data=bytearray(path.read_bytes());data[0]=ord('f');path.write_bytes(data)
        result=self.invoke(workspace,bootstrap,images,config,work)
        self.assertEqual(result.returncode,3)
        rows=[json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
        failures=[row for row in rows if row.get('extraction_status')=='FAILED']
        self.assertTrue(failures,result.stdout+result.stderr)
        for row in failures:
            self.assertEqual(row['stage'],'EXTRACTION')
            diagnostic=row['extractor_diagnostics'][-1]
            self.assertEqual(diagnostic['stage'],'EXTRACTION')
            self.assertIn('cannot open',diagnostic['stderr_preview']);self.assertIn('<redacted-path>',diagnostic['stderr_preview'])
            self.assertNotIn('/outside',diagnostic['stderr_preview']);self.assertLessEqual(len(diagnostic['stderr_preview']),300)
        self.assertNotIn(str(self.base),result.stdout+result.stderr)
        receipt=json.loads((work/'validation-receipt.json').read_text())
        self.assertEqual(receipt['exit_code'],3);self.assertEqual(receipt['reason_code'],'ROOTFS_INCOMPLETE')
        summary=json.loads((work/'validation-summary.json').read_text())
        self.assertEqual(summary['comparisons']['SYSTEM_ONLY']['report_status'],'COMPLETE')
        system=json.loads((work/'report-system/run-summary.json').read_text())
        self.assertNotIn('ROOTFS_INCOMPLETE',json.dumps(system['execution']['partial_reasons']))
