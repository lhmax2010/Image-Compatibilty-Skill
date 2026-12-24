"""Opt-in content-only extraction: fabricated input and host-only sandbox fixture."""
import copy
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_framework import Environment
from compat.flash import PreparationError
from test_support import subprocess_timeout


def volume(files=1, folders=1):
    return '- files cnt : %d\n- folders cnt : %d\n' % (files, folders)


class SuppressTests(Environment):
    def setUp(self):
        super().setUp()
        self.bootstrap=self.base/'bootstrap';(self.bootstrap/'bin').mkdir(parents=True)
        program=self.bootstrap/'bin/extract-fixture'
        shutil.copyfile(Path(sys.executable).resolve(),program);program.chmod(0o755)
        self.source=self.base/'image';self.source.write_bytes(b'fabricated image')
        self.work=self.base/'extract'
        self.spec={'program':'/bin/extract-fixture','args':['-o','{output}','{input}'],
            'version_args':['--version'],'xattr_restore':'suppress',
            'listing':{'program':'/bin/extract-fixture','args':['--list','{input}'],'parser':'vdfs-info'}}
        self.config['preparation']['trusted_extractor']={'enabled':True,'root':str(self.bootstrap),'formats':{'vdfs':self.spec}}
        self.calls=[]

    def extracted(self,listing=None,code=0,error='',cleanup='VERIFIED',stderr='',stdout='',capture=False,mutate=False,mutate_program=False,symlink=False,kind='vdfs'):
        from compat.trusted_extractor import extract
        def invoke(root,program,args,work,tools,source=None,guard=None,**kw):
            self.calls.append((args,kw))
            text='fixture version 1.0' if '--version' in args else volume() if '--list' in args else ''
            if '--list' in args and listing is not None:text=listing
            if '--list' not in args and '--version' not in args:
                out=work/'rootfs';(out/'etc').mkdir(parents=True);(out/'etc/item').write_bytes(b'data')
                if symlink:(out/'alias').symlink_to('etc/item')
                if symlink=='both':(out/'directory-alias').symlink_to('etc',target_is_directory=True)
                if mutate:self.source.write_bytes(b'changed input')
                if mutate_program:
                    with (self.bootstrap/'bin/extract-fixture').open('ab') as stream:stream.write(b'changed program')
                return {'stdout':stdout,'stderr':stderr,'returncode':code,'error':error,'cleanup':cleanup,
                    'stdout_evidence':'evidence/fixture','stderr_evidence':'evidence/fixture','capture_at_limit':capture}
            return {'stdout':text,'stderr':'','returncode':0,'error':'','cleanup':'VERIFIED',
                'stdout_evidence':'evidence/fixture','stderr_evidence':'evidence/fixture','capture_at_limit':False}
        self.record={}
        with patch('compat.trusted_extractor.invoke',side_effect=invoke),patch('compat.xattr_filter.admit_filter',return_value=(b'filter',{'status':'COMPLETE','bwrap_sha256':'fixture'})) as admission,patch('compat.extractor_capability.admit_dac',return_value={'status':'VERIFIED','bwrap_sha256':'fixture','retained_capabilities':['CAP_DAC_OVERRIDE']}):
            result=extract(self.source,kind,self.work,self.tools,record=self.record)
            self.admission_count=admission.call_count
            return result

    def test_vdfs_only_explicit_configuration_and_unchanged_missing_field(self):
        from compat.trusted_extractor import validate
        config=self.config['preparation']['trusted_extractor'];validate(config)
        for kind in ('erofs','squashfs'):
            with self.subTest(kind=kind),self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTOR_CONFIG'):
                validate(config|{'formats':{kind:self.spec}})
        for value in ('restore',False,None,{},'SUPPRESS'):
            with self.subTest(value=value),self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTOR_CONFIG'):
                validate(config|{'formats':{'vdfs':self.spec|{'xattr_restore':value}}})
        old=copy.deepcopy(config);old['formats']['vdfs'].pop('xattr_restore');before=copy.deepcopy(old)
        validate(old);self.assertEqual(old,before)

    def test_clean_zero_exit_has_uncounted_metadata_loss_and_extraction_only_filter(self):
        tree=self.extracted()
        self.assertEqual(tree['extraction_status'],'EXTRACTED_WITH_METADATA_LOSS')
        self.assertEqual(tree['metadata_loss'],{'xattr_restore':'SUPPRESSED_BY_SANDBOX'})
        self.assertEqual(self.record['extractor']['xattr_restore'],'suppress')
        self.assertEqual(self.record['extractor']['retained_capabilities'],['CAP_DAC_OVERRIDE'])
        for key in ('xattrs','smack','acl','file_capabilities'):
            self.assertEqual(tree['evidence_scope'][key],'NOT_RESTORED')
            self.assertFalse(tree['metadata']['/etc/item']['metadata_available'][key])
        self.assertFalse((self.work/'in.img').exists())
        self.assertEqual([bool(kw.get('seccomp_filter')) for _,kw in self.calls],[False,False,True])
        self.assertEqual([bool(kw.get('dac_override')) for _,kw in self.calls],[False,False,True])

    def test_listing_missing_or_unknown_is_not_admitted(self):
        for listing in ('','- folders cnt : 1\n','- files cnt : 1\n'):
            with self.subTest(listing=listing):
                self.work=self.base/('missing-'+str(len(self.calls)))
                with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_UNVERIFIED'):self.extracted(listing=listing)
        self.spec.pop('listing')
        self.work=self.base/'no-listing'
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_UNVERIFIED'):self.extracted()

    def test_wrong_file_or_folder_count_is_rejected(self):
        for files,folders in ((2,1),(1,7)):
            self.work=self.base/('count-'+str(files)+'-'+str(folders))
            with self.subTest(files=files,folders=folders),self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
                self.extracted(listing=volume(files,folders))

    def test_volume_summary_counts_file_and_directory_symlinks_as_paths(self):
        tree=self.extracted(listing=volume(3,1),symlink='both')
        self.assertEqual(tree['extractor']['listing']['count_basis_matched'],'NON_DIRECTORY_PATHS')
        self.assertEqual(tree['extractor']['listing']['folder_count_rule'],'ROOT_EXCLUDED')
        self.assertEqual(tree['regular_files'],1)
        self.assertEqual(tree['non_directory_paths'],3)
        self.assertEqual(tree['directories'],2)

    def test_volume_summary_symlink_count_off_by_one_is_rejected(self):
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
            self.extracted(listing=volume(4,1),symlink='both')

    def test_strict_volume_summary_rejects_unique_inode_only_match(self):
        from compat.trusted_extractor import inventory,listing_counts,match_vdfs_listing
        root=self.base/'hardlink-tree';(root/'folder').mkdir(parents=True)
        (root/'file-a').write_bytes(b'data')
        os.link(root/'file-a',root/'file-b');os.link(root/'file-a',root/'file-c')
        (root/'file-alias').symlink_to('file-a');(root/'folder-alias').symlink_to('folder',target_is_directory=True)
        (root/'second-alias').symlink_to('file-a')
        tree=inventory(root,1024,20,metadata=True);tree['complete']=True
        listing=listing_counts(volume(4,1),'vdfs-info',details=True,require_folders=True)
        self.assertEqual((tree['regular_files'],tree['non_directory_paths'],tree['non_directory_unique_inodes']),(3,6,4))
        self.assertFalse(match_vdfs_listing(tree,listing,strict=True))
        self.assertIsNone(listing['count_basis_matched'])
        self.assertTrue(match_vdfs_listing(tree,listing,strict=False))
        self.assertEqual(listing['count_basis_matched'],'NON_DIRECTORY_UNIQUE_INODES')

    def test_legacy_listing_still_requires_regular_paths_with_symlinks(self):
        self.spec['listing']['parser']='json'
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
            self.extracted(listing=json.dumps({'files':3,'bytes':4,'folders':1}),symlink='both')

    def test_legacy_json_listing_can_supply_strict_folder_and_byte_counts(self):
        self.spec['listing']['parser']='json'
        self.assertEqual(self.extracted(listing=json.dumps({'files':1,'bytes':4,'folders':1}))['extractor']['listing']['folder_count_rule'],'ROOT_EXCLUDED')
        self.work=self.base/'wrong-bytes'
        with self.assertRaisesRegex(PreparationError,'EXTRACTOR_LISTING_MISMATCH'):
            self.extracted(listing=json.dumps({'files':1,'bytes':5,'folders':1}))

    def test_nonzero_exit_or_any_vdfs_error_is_rejected(self):
        for code,text in ((255,''),(0,'[VDFS-ERROR]: cannot set xattr security.FIXTURE for file /etc/item (err:1)\n'),
                          (0,'[VDFS-ERROR]: cannot read data\n')):
            self.work=self.base/('errors-'+str(len(self.calls)))
            with self.subTest(code=code,text=text),self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):
                self.extracted(code=code,stderr=text)

    def test_timeout_capture_cleanup_and_identity_guards_still_apply(self):
        for kwargs,reason in (({'error':'timeout'},'TOOL_TIMEOUT'),({'capture':True},'TRUSTED_EXTRACTION_FAILED'),
                              ({'cleanup':'NOT_VERIFIED'},'TRUSTED_EXTRACTION_FAILED'),({'mutate':True},'INPUT_CHANGED')):
            self.work=self.base/('guards-'+str(len(self.calls)))
            with self.subTest(kwargs=kwargs),self.assertRaisesRegex(PreparationError,reason):self.extracted(**kwargs)

    def test_program_identity_and_stdout_error_are_not_bypassed(self):
        with self.assertRaisesRegex(PreparationError,'INPUT_CHANGED'):self.extracted(mutate_program=True)
        self.work=self.base/'stdout-error'
        with self.assertRaisesRegex(PreparationError,'TRUSTED_EXTRACTION_FAILED'):
            self.extracted(stdout='[VDFS-ERROR]: cannot set xattr security.FIXTURE for file /etc/item (err:1)\n')

    def test_legacy_and_mixed_metadata_loss_rollup_does_not_invent_counts(self):
        from compat.trusted_extractor import merge_metadata_loss
        legacy={'security_xattrs_unset':2,'system_xattrs_unset':1,
            'xattr_names':[{'name':'FIXTURE','count':2}],'system_xattr_names':[{'name':'fixture','count':1}]}
        suppressed={'xattr_restore':'SUPPRESSED_BY_SANDBOX'}
        self.assertEqual(merge_metadata_loss([legacy]),legacy)
        self.assertEqual(merge_metadata_loss([suppressed,suppressed]),suppressed)
        self.assertEqual(merge_metadata_loss([legacy,suppressed]),suppressed|{'observed_restore_errors':legacy})

    def test_default_vdfs_and_other_formats_never_admit_a_filter(self):
        self.spec.pop('xattr_restore')
        for kind in ('vdfs','erofs','squashfs'):
            self.config['preparation']['trusted_extractor']['formats']={kind:self.spec}
            self.work=self.base/('default-'+kind)
            self.assertEqual(self.extracted(kind=kind)['extraction_status'],'EXTRACTED')
            self.assertEqual(self.admission_count,0)
        self.assertTrue(all(not kw.get('seccomp_filter') for _,kw in self.calls))

    def test_filter_fd_is_the_only_passed_fd_and_does_not_change_binds(self):
        from compat.trusted_extractor import invoke,sandbox
        from compat.xattr_filter import build_filter
        if not hasattr(os,'memfd_create'):self.skipTest('B6_MEMFD_UNAVAILABLE')
        self.work.mkdir();payload=build_filter(62,2);seen=[]
        # Only argv/FD transport is mocked here; real kernel enforcement is
        # checked by RealSuppressTests using the exact production invoke path.
        fake=self.base/'bwrap';fake.write_text('fixture');self.config['tools']['bwrap']=str(fake)
        fake.chmod(0o755)
        plain=sandbox(self.bootstrap,'/bin/extract-fixture',[],self.work,self.tools)
        def capture(argv,env,out,err,timeout,limit,cwd,**kw):
            fd=kw['pass_fds'][0];seen.append(fd);self.assertEqual(kw['pass_fds'],(fd,))
            self.assertEqual(os.read(fd,4096),payload)
            index=argv.index('--seccomp');self.assertEqual(argv[index+1],str(fd))
            self.assertEqual(argv[:index]+argv[index+2:],plain)
            self.assertEqual(argv.count('--bind'),1)
            return 0,'','VERIFIED'
        with patch('compat.core.Tools.capture_bounded',side_effect=capture):
            self.assertEqual(invoke(self.bootstrap,'/bin/extract-fixture',[],self.work,self.tools,seccomp_filter=payload)['cleanup'],'VERIFIED')
        with self.assertRaises(OSError):os.fstat(seen[0])


class FilterTests(Environment):
    @staticmethod
    def evaluate(program,arch,nr):
        data=struct.pack('=II',nr,arch);pc=0;acc=0
        rows=list(struct.iter_unpack('=HBBI',program))
        for _ in range(100):
            code,jt,jf,k=rows[pc];pc+=1
            if code==0x20:acc=struct.unpack_from('=I',data,k)[0]
            elif code==0x15:pc+=jt if acc==k else jf
            elif code==0x45:pc+=jt if acc&k else jf
            elif code==0x06:return k
            else:raise AssertionError('Unexpected BPF instruction')
        raise AssertionError('Filter did not terminate')

    def test_bpf_all_xattr_calls_allow_others_and_kill_arch_or_x32(self):
        from compat.xattr_filter import build_filter,PROFILES
        for machine,profile in PROFILES.items():
            program=build_filter(machine,2)
            for nr in profile['syscalls'].values():
                self.assertEqual(self.evaluate(program,profile['audit_arch'],nr),0x00050000)
            for nr in (0,1,39,60,999):self.assertEqual(self.evaluate(program,profile['audit_arch'],nr),0x7fff0000)
            self.assertEqual(self.evaluate(program,profile['audit_arch']^1,1),0x80000000)
            for nr in (0x40000000,0x40000000|next(iter(profile['syscalls'].values()))):
                self.assertEqual(self.evaluate(program,profile['audit_arch'],nr),0x80000000)

    def test_unsupported_machine_or_elf_class_fails_closed(self):
        from compat.xattr_filter import build_filter
        for machine,elf_class in ((999,2),(62,1),(183,1)):
            with self.subTest(machine=machine),self.assertRaisesRegex(PreparationError,'EXTRACTOR_SECCOMP_UNAVAILABLE'):
                build_filter(machine,elf_class)

    def test_bwrap_without_seccomp_is_refused_and_memfd_is_closed(self):
        from compat.xattr_filter import admit_filter,filter_fd,build_filter
        with patch.object(self.tools,'path',return_value='/fixture/bwrap'),patch.object(self.tools,'run',return_value={'stdout':'--bind SRC DEST','stderr':'','returncode':0,'error':''}):
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_SECCOMP_UNAVAILABLE'):
                admit_filter({'e_machine':62,'elf_class':2},self.tools)
        if not hasattr(os,'memfd_create'):self.skipTest('B6_MEMFD_UNAVAILABLE')
        with filter_fd(build_filter(62,2)) as fd:
            self.assertEqual(os.read(fd,4096),build_filter(62,2))
            with self.assertRaises(OSError):os.write(fd,b'x')
        with self.assertRaises(OSError):os.fstat(fd)

    def test_probe_cleanup_and_memfd_failure_are_fail_closed(self):
        from compat.xattr_filter import admit_filter,filter_fd
        probe={'stdout':'  --seccomp FD  load filter','returncode':0,'error':'','local_process_group_status':'NOT_VERIFIED'}
        with patch.object(self.tools,'path',return_value='/fixture/bwrap'),patch.object(self.tools,'run',return_value=probe):
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_SECCOMP_UNAVAILABLE'):
                admit_filter({'e_machine':62,'elf_class':2},self.tools)
        with patch('compat.xattr_filter.os.memfd_create',side_effect=OSError('fixture unavailable'),create=True):
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_SECCOMP_UNAVAILABLE'):
                with filter_fd(b'fixture'):self.fail('Cannot enter an unavailable filter')


# Reviewed HOST fixture. It only creates private output directories, attempts
# metadata restore, and writes three small files if every call returned zero.
# It never executes or interprets the fabricated input image.
HOST_FIXTURE=r'''
#define _GNU_SOURCE
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/xattr.h>
int main(int argc,char **argv){
 if(argc==1){puts("vdfs tool version : 1.70-fixture");return 122;}
 if(argc==3&&!strcmp(argv[1],"--list")){
  puts("- files cnt : 3\n- folders cnt : 4");return 0;
 }
 if(argc==2&&!strcmp(argv[1],"--cap-check")){
  unsigned long long eff=0;unsigned nnp=0;char line[512];
  FILE*f=fopen("/proc/self/status","r");if(!f)return 94;
  while(fgets(line,sizeof line,f)){sscanf(line,"CapEff: %llx",&eff);sscanf(line,"NoNewPrivs: %u",&nnp);}fclose(f);
  int fd=open("/readonly-control",O_WRONLY);int denied=fd<0&&errno==EROFS;if(fd>=0)close(fd);
  printf("{\"CapEff\":\"%016llx\",\"NoNewPrivs\":%u,\"readonly_denied\":%s}\n",eff,nnp,denied?"true":"false");
  return eff==2&&nnp==1&&denied?0:95;
 }
 if(argc!=4||strcmp(argv[1],"-o"))return 2;
 char path[4096];int failures=0;
 if(mkdir(argv[2],0700))return 3;
 snprintf(path,sizeof path,"%s/etc",argv[2]);if(mkdir(path,0700))return 4;
 for(int i=0;i<3;i++){
  snprintf(path,sizeof path,"%s/etc/d%d",argv[2],i);if(mkdir(path,0700))return 5;
  int fd=open(path,O_RDONLY|O_DIRECTORY);if(fd<0)return 6;
  const char *names[]={"security.SMACK64","system.posix_acl_access"};
  for(int j=0;j<2;j++){
   int rc=i==0?setxattr(path,names[j],"x",1,0):i==1?lsetxattr(path,names[j],"x",1,0):fsetxattr(fd,names[j],"x",1,0);
   if(rc){failures++;fprintf(stderr,"[VDFS-ERROR]: cannot set xattr %s for file %s (err:%d)\n",names[j],path,errno);}
  }
  close(fd);
 }
 /* No dereference or write is possible with these null setxattrat operands.
    Native Linux x86-64 and AArch64 reserve syscall 463 for setxattrat. */
#if defined(__x86_64__) || defined(__aarch64__)
 if(syscall(463,0,0,0,0,0,0)!=0){failures++;fputs("[VDFS-ERROR]: fixture setxattrat failed\n",stderr);}
#endif
 if(failures)return 255;
 snprintf(path,sizeof path,"%s/etc/d0",argv[2]);if(chmod(path,0644))return 9;
 for(int i=0;i<3;i++){
  snprintf(path,sizeof path,"%s/etc/d%d/item",argv[2],i);
  FILE*f=fopen(path,"w");if(!f)return 233;fputs("fixture\n",f);if(fclose(f))return 8;
 }
 return 0;
}
'''


@unittest.skipUnless(all(shutil.which(tool) for tool in ('gcc','bwrap')), 'B6_HOST_GCC_OR_BWRAP_UNAVAILABLE')
class RealSuppressTests(Environment):
    def fixture(self):
        from compat.trusted_extractor import admit_program
        from compat.xattr_filter import admit_filter
        bwrap=shutil.which('bwrap')
        help_result=subprocess.run([bwrap,'--help'],capture_output=True,text=True,timeout=subprocess_timeout(10))
        if '--seccomp FD' not in help_result.stdout:self.skipTest('B6_BWRAP_SECCOMP_UNAVAILABLE')
        probe=subprocess.run([bwrap,'--unshare-all','--die-with-parent','--ro-bind','/','/','--','/usr/bin/true'],
            capture_output=True,timeout=subprocess_timeout(10))
        if probe.returncode:self.skipTest('B6_UNPRIVILEGED_USER_NAMESPACE_UNAVAILABLE')
        self.bootstrap=self.base/'bootstrap';(self.bootstrap/'bin').mkdir(parents=True)
        c=self.base/'extract.c';c.write_text(HOST_FIXTURE)
        binary=self.bootstrap/'bin/extract-fixture'
        compiled=subprocess.run(['gcc','-static',str(c),'-o',str(binary)],capture_output=True,timeout=subprocess_timeout(60))
        if compiled.returncode:self.skipTest('B6_HOST_STATIC_C_RUNTIME_UNAVAILABLE')
        admitted=admit_program(self.bootstrap,'/bin/extract-fixture')
        self.assertIn(admitted['e_machine'],(62,183))
        (self.bootstrap/'readonly-control').write_bytes(b'read-only fixture')
        self.spec={'program':'/bin/extract-fixture','args':['-o','{output}','{input}'],
            'preserves_mode':False,
            'listing':{'program':'/bin/extract-fixture','args':['--list','{input}'],'parser':'vdfs-info'}}
        self.config['preparation']['trusted_extractor']={'enabled':True,'root':str(self.bootstrap),'formats':{'vdfs':self.spec}}
        data=bytearray(8192);data[1024:1032]=b'VDFS0004'
        self.images=self.base/'images';self.images.mkdir();self.image=self.images/'system.img';self.image.write_bytes(data)
        self.config['preparation']['system_partition']='system.img'
        return binary

    def test_real_bwrap_failure_without_suppression_and_success_with_it(self):
        from compat.trusted_extractor import extract,invoke,GUEST_WORK,admit_program
        from compat.xattr_filter import build_filter
        from compat.core import hash_file
        binary=self.fixture();before=(hash_file(binary),hash_file(self.image))
        failed={}
        with self.assertRaises(PreparationError):extract(self.image,'vdfs',self.base/'normal',self.tools,record=failed)
        self.assertEqual(failed['extractor']['exit_code'],255)
        self.assertEqual(failed['extractor']['cleanup'],'VERIFIED')
        self.assertEqual(list((self.base/'normal/rootfs').rglob('item')),[])
        # Isolate the permission failure: seccomp alone cannot traverse 0644.
        control=self.base/'filter-without-dac';control.mkdir()
        try:
            result=invoke(self.bootstrap,'/bin/extract-fixture',['-o',GUEST_WORK+'/rootfs',GUEST_WORK+'/in.img'],
                          control,self.tools,seccomp_filter=build_filter(admit_program(self.bootstrap,'/bin/extract-fixture')['e_machine'],2))
            self.assertEqual(result['returncode'],233);self.assertEqual(result['cleanup'],'VERIFIED')
        finally:
            if (control/'rootfs/etc/d0').exists():(control/'rootfs/etc/d0').chmod(0o700)
        self.spec['xattr_restore']='suppress'
        tree=extract(self.image,'vdfs',self.base/'suppressed',self.tools)
        self.assertEqual(tree['extractor']['exit_code'],0)
        self.assertEqual(tree['extractor']['cleanup'],'VERIFIED')
        self.assertEqual(tree['extractor']['retained_capabilities'],['CAP_DAC_OVERRIDE'])
        self.assertEqual(tree['extractor']['capability_admission']['observed']['CapEff'],'0000000000000002')
        self.assertEqual(tree['extractor']['capability_admission']['observed']['NoNewPrivs'],1)
        self.assertEqual(tree['regular_files'],3);self.assertEqual(tree['directories'],5)
        self.assertEqual(tree['extractor']['listing']['folder_count_rule'],'ROOT_EXCLUDED')
        self.assertEqual(tree['metadata_loss'],{'xattr_restore':'SUPPRESSED_BY_SANDBOX'})
        self.assertEqual(tree['extractor']['vdfs_errors']['by_reason'],{})
        self.assertEqual(tree['extractor']['version_status'],'VERSION_UNPARSED')
        for path in (tree['root']/'etc').iterdir():
            self.assertNotIn('security.SMACK64',os.listxattr(path))
            self.assertNotIn('system.posix_acl_access',os.listxattr(path))
        self.assertEqual(before,(hash_file(binary),hash_file(self.image)))
        self.assertEqual(sorted(p.name for p in self.bootstrap.iterdir()),['bin','readonly-control'])

    def test_real_retained_capability_still_cannot_write_read_only_mount(self):
        from compat.trusted_extractor import invoke,admit_program
        from compat.xattr_filter import build_filter
        from compat.extractor_capability import admit_dac
        from compat.core import hash_file
        self.fixture();work=self.base/'readonly-check';work.mkdir()
        payload=build_filter(admit_program(self.bootstrap,'/bin/extract-fixture')['e_machine'],2)
        proof=admit_dac(work,self.tools,payload);self.assertEqual(proof['status'],'VERIFIED')
        before=hash_file(self.bootstrap/'readonly-control')
        result=invoke(self.bootstrap,'/bin/extract-fixture',['--cap-check'],work,self.tools,seccomp_filter=payload,dac_override=True)
        self.assertEqual(result['returncode'],0);self.assertEqual(result['cleanup'],'VERIFIED')
        self.assertEqual(json.loads(result['stdout']),{'CapEff':'0000000000000002','NoNewPrivs':1,'readonly_denied':True})
        self.assertEqual(hash_file(self.bootstrap/'readonly-control'),before)

    def test_live_guard_records_0644_gap_and_final_scan_enforces_limits(self):
        from compat.trusted_extractor import extract
        if os.geteuid()==0:self.skipTest('B6B_NONROOT_LIVE_INVENTORY_OBSERVER_REQUIRED')
        ending=' return 0;\n}\n'
        self.assertEqual(HOST_FIXTURE.count(ending),1)
        # Keep the known private 0644 directory present for multiple real guard
        # polls. Only this reviewed host fixture waits; production is unchanged.
        delayed=HOST_FIXTURE.replace(ending,' usleep(300000);return 0;\n}\n')
        with patch(__name__+'.HOST_FIXTURE',delayed):self.fixture()
        self.spec['xattr_restore']='suppress';record={}
        tree=extract(self.image,'vdfs',self.base/'live-readable',self.tools,record=record)
        self.assertEqual(tree['regular_files'],3)
        self.assertGreater(record['extractor']['live_inventory']['by_scope']['rootfs']['EXTRACTOR_ENTRY_UNREADABLE'],0)
        self.assertTrue(any(d['reason_code']=='EXTRACTOR_ENTRY_UNREADABLE' for d in record['extractor']['diagnostics']))
        self.assertEqual(tree['entry_errors'],[])
        # Two visible files are 16 bytes; the hidden file makes the total 24.
        # Live observation may omit it, but the final normalized scan must fail.
        self.config['analysis']['max_extract_bytes']=20;limited={}
        with self.assertRaisesRegex(PreparationError,'EXTRACT_LIMIT_EXCEEDED'):
            extract(self.image,'vdfs',self.base/'live-oversize',self.tools,record=limited)
        self.assertEqual(limited['extractor']['exit_code'],0)
        self.assertEqual(limited['extractor']['cleanup'],'VERIFIED')
        self.assertGreater(limited['extractor']['live_inventory']['by_scope']['rootfs']['EXTRACTOR_ENTRY_UNREADABLE'],0)

    def test_native_entrypoints_assembly_resume_views_collection_and_summary(self):
        from test_framework import SKILL
        from compat.assembly import plan_identity,resume
        from compat.core import hash_file
        self.fixture();self.spec['xattr_restore']='suppress'
        pin=plan_identity(self.images,self.tools)
        self.spec.pop('xattr_restore');other=plan_identity(self.images,self.tools);self.spec['xattr_restore']='suppress'
        self.assertNotEqual(pin['configuration_sha256'],other['configuration_sha256'])
        custom=self.base/'formats.json';custom.write_text(json.dumps({'formats':{'vdfs':self.spec}}))
        work=self.base/'.local-work/native-validation'
        command=[sys.executable,str(SKILL/'scripts/vd_validate.py'),'--workspace',str(self.base),'--work',str(work),
            '--tool',str(SKILL),
            '--gcc-bootstrap',str(self.bootstrap),'--llvm-bootstrap',str(self.bootstrap),
            '--gcc-images',str(self.images),'--llvm-images',str(self.images),
            '--system-partition','system.img','--preparation-config',str(custom)]
        result=subprocess.run(command,capture_output=True,text=True,timeout=subprocess_timeout(180))
        self.assertIn(result.returncode,(0,1,3),result.stdout+result.stderr)
        for side in ('baseline','candidate'):
            for suffix in ('assembled','system'):
                prepared=work/(side+'-'+suffix)
                value=json.loads((prepared/'extraction-manifest.json').read_text())
                self.assertEqual(value['status'],'READY');self.assertEqual(value['metadata_loss'],{'xattr_restore':'SUPPRESSED_BY_SANDBOX'})
                self.assertEqual(value['coverage']['evidence_scope']['file_capabilities'],'NOT_RESTORED')
            before=hash_file(work/(side+'-assembled/extraction-manifest.json'))
            from compat.core import load_config,Tools
            replay_tools=Tools(self.base/(side+'-resume-tools'),load_config(work/(side+'-engine.json')))
            self.assertEqual(resume(self.images,work/(side+'-assembled'),replay_tools)['metadata_loss'],{'xattr_restore':'SUPPRESSED_BY_SANDBOX'})
            self.assertEqual(before,hash_file(work/(side+'-assembled/extraction-manifest.json')))
            replay_tools.config['preparation']['trusted_extractor']['formats']['vdfs'].pop('xattr_restore')
            with self.assertRaisesRegex(PreparationError,'PREPARATION_RESUME_MISMATCH'):
                resume(self.images,work/(side+'-assembled'),replay_tools)
        from compat.images import Image
        image=Image(work/'baseline-assembled',self.workspace,self.tools,'fixture')
        declared={key:True for key in ('xattrs','acl','smack','file_capabilities')}
        self.assertTrue(all(image.evidence_scope(declared)[k]=='NOT_RESTORED' for k in declared))
        for suffix in ('assembled','system'):
            value=json.loads((work/('report-'+suffix)/'run-summary.json').read_text())
            for side in ('baseline','candidate'):
                self.assertEqual(value['extraction_metadata'][side]['metadata_loss'],{'xattr_restore':'SUPPRESSED_BY_SANDBOX'})
            from compat.core import read_manifest
            manifest=read_manifest(work/('report-'+suffix)/'baseline-manifest.json.gz')
            self.assertEqual(manifest['image']['extraction_metadata_loss'],{'xattr_restore':'SUPPRESSED_BY_SANDBOX'})
            self.assertEqual(manifest['image']['security_metadata_status']['status'],'UNKNOWN')
            from compat.layer_summary import read_summary
            counts=read_summary(work/('report-'+suffix))
            self.assertEqual(counts['extraction_metadata']['baseline']['metadata_loss']['xattr_restore'],'SUPPRESSED_BY_SANDBOX')
        lines=[json.loads(line) for line in result.stdout.splitlines() if line.startswith('{')]
        parts=[line for line in lines if line.get('extraction_status')=='EXTRACTED_WITH_METADATA_LOSS']
        self.assertEqual(len(parts),2)
        self.assertTrue(all(p['metadata_loss']=={'xattr_restore':'SUPPRESSED_BY_SANDBOX'} for p in parts))
        self.assertTrue(all(p['metadata_availability']['file_capabilities']=='NOT_RESTORED' for p in parts))
        config=self.base/'prepare.json';config.write_text(json.dumps({'preparation':self.config['preparation']}))
        out=self.base/'prepared-cli'
        result=subprocess.run([sys.executable,str(SKILL/'scripts/prepare_image.py'),str(self.images),'--output',str(out),
            '--assemble','--config',str(config)],capture_output=True,text=True,timeout=subprocess_timeout(60))
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)
        self.assertEqual(json.loads((out/'extraction-manifest.json').read_text())['metadata_loss'],{'xattr_restore':'SUPPRESSED_BY_SANDBOX'})
