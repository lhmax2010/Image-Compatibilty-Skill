from test_support import subprocess_timeout
import json
from test_wp5 import ReplayFixture
from test_static_fixes import elf, symbol
from compat.requirements import image_requirements
from compat.compiler_runtime import runtime_summary
from compat.test_scope import TestScope


class ImageTests(ReplayFixture):
    def test_t_img_availset(self):
        def side(export):
            provider = elf('/p', type='DYN',soname='p',version_definitions=[{'name':'V'}],
                           exports=[symbol(export+'@@V')])
            consumer = elf('/a',needed=['p'],imports=[symbol('s@V')|{'version_file':'p'},
                                                       symbol('missing@V')|{'version_file':'p'}])
            return self.manifest(provider,consumer)|{'filesystem_path_inventory_complete':True,
                'collector_execution':{'readelf':{'status':'COMPLETE','attempted':2}}}
        a,b = side('s'),side('other')
        self.write_inputs(a,b)
        rc,out = self.replay('img')
        self.assertIn(rc,(0,1))
        stats = json.loads((out/'run-summary.json').read_text())['statistics']['requirements']
        self.assertEqual(stats['scope'],'IMAGE_AVAILABLE_SET')
        self.assertEqual(stats['by_kind']['VERSIONED_IMPORT'],dict(satisfied=0,failed=1,unknown=1))
        self.assertEqual(stats['by_reason']['ALSO_UNSATISFIED_IN_BASELINE'],1)
        for receipt in ({}, {'readelf':{'status':'NOT_EXECUTED','reason_code':'DISABLED'}}):
            summary,_ = image_requirements(a,b|{'elf_objects':[],'collector_execution':receipt},
                                           self.config,None,None)
            self.assertEqual(summary['by_kind']['DT_NEEDED']['failed'],0)
            self.assertEqual(summary['by_kind']['DT_NEEDED']['unknown'],1)
        self.config['loader']['environments'] = dict(baseline={'model':'glibc'},candidate={'model':'glibc'})
        self.assertEqual(image_requirements(a,b,self.config,None,None),(None,[]))

    def test_t_img_runtime_closure(self):
        names = ['libstdc++.so.6','libc++.so.1']
        m = self.manifest(elf('/app',needed=names),*(elf('/'+n,type='DYN',soname=n) for n in names))
        m['filesystem_path_inventory_complete'] = True
        summary,_,_ = runtime_summary(m,m,self.config,None,TestScope(self.config))
        self.assertEqual(summary['scope'],'IMAGE_AVAILABLE_SET')
        self.assertEqual(summary['mixed']['MIXED_CXX_RUNTIME']['candidate'],1)

    def test_t_kmod_crc(self):
        from compat.kernel_modules import compare_modules,read_metadata
        def module(magic,crc):
            info = b'vermagic='+magic+b'\0depends=x\0'
            record = crc.to_bytes(4,'little')+b'x'+bytes(59)
            path = self.base/'sample'
            path.write_bytes(info+record)
            sections = [(0,'.modinfo','PROGBITS','0','0',hex(len(info)),''),(1,'__versions','PROGBITS',
                        '0',hex(len(info)),'40','')]
            return read_metadata(path,sections,4,'little')
        def side(meta,extra):
            return self.manifest(elf('/m.ko',type='REL',module_metadata=meta),elf(extra,type='REL'))
        old = module(b'one',2)
        self.assertEqual(old,dict(vermagic='one',depends='x',import_crc={'x':2}))
        for new,equal,changed,gap in ((module(b'one',3),1,1,0),(module(b'two',2),0,0,0),({},0,0,1)):
            totals,rows = compare_modules(side(old,'/old.ko'),side(new,'/new.ko'))
            self.assertEqual((totals['vermagic_equal'],totals['total_changed_crcs'],totals['crc_unmeasured']),
                             (equal,changed,gap))
            self.assertEqual(len([r for r in rows if r['severity']=='INFO']),2)
            self.assertEqual(len([r for r in rows if r['severity']=='HIGH']),1-gap)

    def test_t_same_content(self):
        from unittest.mock import patch
        from compat.collect import collect
        from compat.images import Image
        from compat.elf import collect_elf
        root = self.base/'root'
        root.mkdir()
        header = bytearray(52)
        header[:7] = b'\x7fELF\x01\x01\x01'
        header[18] = 40
        for name in ('one','two'):
            (root/name).write_bytes(header)
        self.config['analysis']['modes'] = ['elf']
        image = Image(root,self.workspace,self.tools,'baseline')
        failed = dict(returncode=1,error='',stdout='',stderr='bad header',stdout_truncated=False,
                      stdout_evidence='evidence/x',stderr_evidence='evidence/y')
        with patch('compat.collect.collect_elf',wraps=collect_elf) as extract, patch.object(
                self.tools,'run', return_value=failed) as tool_run:
            m = collect(image,'fixture','baseline','quick',self.tools,self.workspace)
        self.assertEqual(extract.call_count,1)
        self.assertEqual(tool_run.call_count,3)  # Primary ELF, internal symbols and relocations: once per content.
        a,b = m['elf_objects']
        self.assertEqual([a['path'],b['path']],['/one','/two'])
        self.assertEqual(a['evidence'],b['evidence'])
        rows = [r for r in self.tools.records if r.get('reason_code')=='OBJECT_INCOMPLETE']
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['header'],dict(file_size=52,type=0,machine=40,
                         e_shnum=0,e_phnum=0,e_shstrndx=0,e_ehsize=0,e_phentsize=0,
                         e_shentsize=0,e_phoff=0,e_shoff=0,**{'class':'ELF32'}))
        self.assertIn('returncode',rows[0])

    def test_optional_note_exit(self):
        from unittest.mock import patch
        from compat.elf import collect_elf
        sample = self.base/'example'
        sample.write_bytes(b'fixture')
        output = ('  Class: ELF64\n  Type: DYN\n  Machine: Synthetic\n'
                  '  [ 0] NULL 000000 000000 000000 00 0 0 0\n  NOTE 0x000000 0x000168 0x000168 0x00000 0x00000 R 0x4\n')
        response = dict(returncode=1,error='',stdout=output,stderr='',stdout_truncated=False,
                        stderr_truncated=False,stdout_evidence='evidence/x',stderr_evidence='evidence/y')
        with patch.object(self.tools,'path',return_value='readelf'), patch.object(
                self.tools,'run',side_effect=lambda argv,**kw:response|{'returncode':1 if '-n' in argv else 0}) as run:
            result = collect_elf(sample,'/sample',self.tools,'quick')
        self.assertTrue(result['complete'])
        self.assertEqual(result['notes_status'],'NOT_VERIFIED')
        self.assertEqual(result['arch_attributes_status'],'NOT_VERIFIED')
        self.assertEqual(len([c for c in run.call_args_list if '-h' in c.args[0]]),3)
        self.assertEqual(run.call_count,5)  # Three interface attempts plus separate internal and relocation inventories.
        self.assertNotIn('-n',run.call_args.args[0])

    def test_t_version_header(self):
        from test_framework import SKILL
        version = (SKILL/'VERSION').read_text().strip()
        titles = [s for s in (SKILL/'SKILL.md').read_text().splitlines() if s.startswith('# ')]
        self.assertEqual(titles,[f'# Tizen Image Compatibility v{version}'])

    def test_t_img_rootfs_cli(self):
        import shutil
        import subprocess
        from make_synthetic_fixture import create
        from tizen_compat import main

        compiler = shutil.which('gcc')
        if not compiler:
            self.skipTest('GCC is needed to build the synthetic ELF pair')
        roots = self.base/'roots'
        create(roots)
        lib = roots/'baseline/usr/lib'
        source = self.base/'consumer.c'
        source.write_text('extern int public_removed(void); int call(void){return public_removed();}')
        consumer = lib/'consumer'
        subprocess.run([compiler,'-shared','-fPIC','-nostdlib',str(source),'-L'+str(lib),
                        '-lsynthetic','-o',str(consumer)],check=True,timeout=subprocess_timeout(30))
        shutil.copyfile(consumer,roots/'candidate/usr/lib/consumer')
        config = self.base/'modes.json'
        config.write_text(json.dumps({'analysis':{'modes':['linking']}}))
        rc = main(['--baseline',str(roots/'baseline'),'--candidate',str(roots/'candidate'),
                   '--mode','static','--config',str(config),'--output',str(self.base/"image-result")])
        self.assertEqual(rc,1)
        stats = json.loads((self.base/"image-result"/'run-summary.json').read_text())['statistics']['requirements']
        self.assertEqual(stats['scope'],'IMAGE_AVAILABLE_SET')
        self.assertEqual(stats['by_kind']['VERSIONED_IMPORT']['failed'],1)
