"""Archive member identities are data, never extraction paths or commands."""
from test_framework import Environment
from test_elf_structure import image32
from compat.object_formats import inventory_object
import io
import hashlib
import struct
import stat
import time


def member(name,data):
    header=(name.ljust(16)+'0'.ljust(12)+'0'.ljust(6)+'0'.ljust(6)+'100644'.ljust(8)+str(len(data)).ljust(10)+'`\n').encode()
    return header+data+(b'\n' if len(data)%2 else b'')


class ObjectFormatTests(Environment):
    def inspect(self,data,**kwargs):
        path=self.base/'fixture';path.write_bytes(data)
        result=inventory_object(path,**kwargs)
        self.assertEqual(path.read_bytes(),data)
        return result

    def test_regular_gnu_and_bsd_member_names_and_elf_magic(self):
        data=b'!<arch>\n'+member('//',b'long_fixture_member.o/\n')+member('/0',image32())
        result=self.inspect(data)
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['members'][0]['name'],'long_fixture_member.o')
        self.assertEqual(result['counts']['by_format']['ELF'],1)
        name=b'bsd_fixture.o'
        result=self.inspect(b'!<arch>\n'+member('#1/'+str(len(name)),name+image32()))
        self.assertEqual(result['members'][0]['name'],name.decode())

    def test_bitcode_is_not_misrepresented_as_ordinary_elf(self):
        result=self.inspect(b'!<arch>\n'+member('fixture.bc/',b'BC\xc0\xde'+b'fixture'))
        self.assertEqual(result['counts']['by_format']['LLVM_BITCODE'],1)
        self.assertFalse(result['members'][0]['ordinary_elf'])
        self.assertEqual(self.inspect(b'BC\xc0\xdepayload')['format'],'LLVM_BITCODE')
        self.assertEqual(self.inspect(b'\xde\xc0\x17\x0b'+bytes(16))['format'],'LLVM_BITCODE')

    def test_gcc_lto_marker_is_distinct_from_an_ordinary_relocatable(self):
        data=bytearray(image32());struct.pack_into('<H',data,16,1)
        name=b'.gnu.lto_fixture';names=b'\0'+name+b'\0.shstrtab\0'
        data[192:192+len(names)]=names
        struct.pack_into('<I',data,336,2+len(name));struct.pack_into('<I',data,336+20,len(names))
        result=self.inspect(b'!<arch>\n'+member('fixture.o/',data))
        self.assertEqual(result['counts']['by_format']['GCC_LTO_IR'],1)
        self.assertFalse(result['members'][0]['ordinary_elf'])

    def test_thin_archive_is_never_followed_into_host_files(self):
        result=self.inspect(b'!<thin>\n'+member('/outside/member.o',b''))
        self.assertEqual(result['status'],'NOT_EXECUTED')
        self.assertEqual(result['reason_codes'],['THIN_ARCHIVE_EXTERNAL_MEMBERS_UNSUPPORTED'])

    def test_budget_and_truncation_preserve_an_explicit_incomplete_status(self):
        data=b'!<arch>\n'+member('one.o/',image32())+member('two.o/',image32())
        self.assertEqual(self.inspect(data,max_members=1)['status'],'PARTIAL')
        self.assertEqual(self.inspect(data[:-20])['status'],'PARTIAL')
        self.assertEqual(self.inspect(data,max_bytes=32)['status'],'PARTIAL')

    def test_member_path_is_not_used_as_a_host_path(self):
        result=self.inspect(b'!<arch>\n'+member('../outside.o/',image32()))
        self.assertEqual(result['status'],'COMPLETE')
        self.assertEqual(result['members'][0]['name'],'../outside.o')
        self.assertFalse((self.base.parent/'outside.o').exists())

    def test_invalid_long_name_offsets_are_not_guessed(self):
        for offset in ('/1','/99'):
            result=self.inspect(b'!<arch>\n'+member('//',b'fixture.o/\n')+member(offset,image32()))
            self.assertEqual(result['status'],'PARTIAL')
            self.assertIn('AR_LONG_NAME_INVALID',result['reason_codes'])

    def test_index_headers_also_consume_the_member_limit(self):
        result=self.inspect(b'!<arch>\n'+member('/',b'')+member('/',b''),max_members=1)
        self.assertEqual(result['status'],'PARTIAL')

    def test_later_truncation_does_not_erase_an_observed_member(self):
        data=b'!<arch>\n'+member('one.o/',image32())+member('two.o/',image32())[:-20]
        result=self.inspect(data)
        self.assertEqual(result['status'],'PARTIAL')
        self.assertEqual([m['name'] for m in result['members']],['one.o'])

    def test_rootfs_container_inventory_does_not_turn_members_into_installed_elfs(self):
        from compat.collect import collect
        from compat.images import Image
        root=self.base/'root';root.mkdir();self.config['analysis']['modes']=['elf']
        (root/'fixture.bin').write_bytes(b'!<arch>\n'+member('one.o/',image32()))
        result=collect(Image(root,self.workspace,self.tools,'baseline'),'fixture','baseline','static',self.tools,self.workspace)
        self.assertEqual(result['elf_objects'],[])
        self.assertEqual(len(result['object_formats']),1)
        self.assertEqual(result['object_formats'][0]['counts']['by_format']['ELF'],1)

    def test_payload_stream_preserves_ir_identity_without_installing_or_executing(self):
        from compat.rpm_payload import file_content
        data=b'!<arch>\n'+member('one.bc/',b'BC\xc0\xdefixture')
        sha,crc,record,is_elf=file_content(io.BytesIO(data),len(data),self.workspace/'scratch',self.tools,'static','/lib/fixture.a',True)
        self.assertEqual(sha,hashlib.sha256(data).hexdigest())
        self.assertFalse(is_elf)
        self.assertEqual(record['_object_format']['format'],'AR')
        self.assertFalse((self.workspace/'scratch').exists())

    def test_cpio_routes_container_hardlinks_separately_from_elf_objects(self):
        from test_rpm_payload import newc
        from compat.rpm_payload import scan_cpio
        data=b'!<arch>\n'+member('fixture.bc/',b'BC\xc0\xdefixture')
        mode=stat.S_IFREG|0o644
        payload=newc([('usr/lib/first.a',mode,b'',2,44),('usr/lib/second.a',mode,data,2,44)])
        rows,objects,elf_count=scan_cpio(io.BytesIO(payload),self.workspace,self.tools,'static',True,time.monotonic()+30)
        self.assertEqual(objects,[]);self.assertEqual(elf_count,0)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['object_format']['path'],'/usr/lib/first.a')
        self.assertEqual(rows[1]['object_format']['path'],'/usr/lib/second.a')
        self.assertEqual(rows[0]['object_format']['detail_file'],rows[1]['object_format']['detail_file'])


class RealArchiveRpmTests(Environment):
    def test_real_rpm_payload_workflow_keeps_member_elf_separate_and_reuse_identity(self):
        import shutil,json
        import test_wp2 as fixtures
        from compat.core import read_manifest
        from tizen_compat import main
        for tool in ('gcc','rpmbuild','rpm','rpm2cpio','readelf'):
            if not shutil.which(tool):self.skipTest('Archive RPM integration requires local '+tool)
        helper=fixtures.RepositoryFixtures();helper.setUp();self.addCleanup(helper.doCleanups)
        helper.library('fixture','synthetic.so','int synthetic_member(void){return 1;}')
        archive=helper.root/'fixture.a'
        archive.write_bytes(b'!<arch>\n'+member('fixture.o/',(helper.root/'fixture.o').read_bytes()))
        repository=helper.root/'repository'
        helper.rpm(repository,'synthetic-archive',{'/usr/lib/fixture.a':archive})
        config=self.base/'config.json';config.write_text('{"analysis":{"modes":["elf"]}}')
        output=self.base/'fresh'
        self.assertEqual(main(['--baseline',str(repository),'--candidate',str(repository),'--mode','static',
                               '--config',str(config),'--output',str(output)]),0)
        a=read_manifest(output/'baseline-manifest.json')
        self.assertEqual(a['elf_objects'],[])
        self.assertEqual(len(a['object_formats']),1)
        self.assertEqual(a['object_formats'][0]['counts']['by_format']['ELF'],1)
        self.assertTrue(a['object_formats'][0]['path'].startswith('/@rpm/'))
        before={p.name:p.read_bytes() for p in output.iterdir() if p.is_file()}
        reused=self.base/'reused'
        self.assertEqual(main(['--reuse',str(output),'--output',str(reused),'--mode','static',
                               '--config',str(config)]),0)
        again=read_manifest(reused/'baseline-manifest.json')
        self.assertEqual(a['object_formats'],again['object_formats'])
        self.assertEqual(before,{p.name:p.read_bytes() for p in output.iterdir() if p.is_file()})
