"""Image facts remain separate from process context and original findings."""
import copy
import gzip
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment
from test_loader_profile import new_cache


class ImageEvidenceTests(Environment):
    def test_config_include_glob_follows_image_directory_alias_without_host_resolution(self):
        root=self.tree('root');(root/'usr/settings').mkdir();(root/'usr/settings/one.conf').write_text('/synthetic/library\n')
        (root/'etc/ld.so.conf.d').symlink_to('../usr/settings',target_is_directory=True)
        (root/'etc/ld.so.conf').write_text('include /etc/ld.so.conf.d/*.conf\n')
        manifest=self.collect(root,'baseline')
        self.assertEqual(manifest['loader_profile']['config']['configured_cache_dirs'],['/synthetic/library'])

    def test_explicit_operator_cache_is_not_overwritten_by_partial_image_facts(self):
        import copy
        root=self.tree('root');(root/'etc/ld.so.cache').write_bytes(b'unsupported image cache')
        operator={'model':'glibc','environment_complete':True,'cache_complete':True,
                  'cache':{'libfixture.so.1':['/usr/lib/libfixture.so.1']},'default_dirs':['/usr/lib']}
        self.config['loader']['environments']['baseline']=copy.deepcopy(operator)
        manifest=self.collect(root,'baseline')
        self.assertEqual(manifest['loader_profile']['status'],'PARTIAL')
        self.assertEqual(manifest['loader_environment'],operator)
        self.assertTrue(manifest['image_loader_environment']['cache_complete'])
        self.assertEqual(manifest['image_loader_environment']['cache_source'],'OPERATOR_CONFIGURED')

    def test_loader_directory_preview_is_bounded_and_full_evidence_is_preserved(self):
        import json
        from compat.analysis_detail import read_detail
        root=self.tree('root');(root/'etc/ld.so.conf').write_text(''.join('/synthetic/'+str(n)+'\n' for n in range(500)))
        manifest=self.collect(root,'baseline');profile=manifest['loader_profile']
        self.assertEqual(profile['config']['configured_cache_dirs_count'],500)
        self.assertLess(len(json.dumps(profile)),12000)
        detail=read_detail(self.output,profile['detail_file'])
        self.assertEqual(len(detail['config']['configured_cache_dirs']),500)

    def tree(self,name):
        root=self.base/name;(root/'etc').mkdir(parents=True);(root/'usr/lib').mkdir(parents=True)
        (root/'etc/ld.so.conf').write_bytes(b'/usr/lib\n')
        (root/'etc/ld.so.cache').write_bytes(new_cache())
        (root/'usr/lib/libfixture.so.1').write_bytes(b'observed library bytes')
        return root

    def collect(self,root,label):
        from compat.images import Image
        from compat.collect import collect
        self.config['analysis']['modes']=['filesystem','linking']
        return collect(Image(root,self.workspace,self.tools,label),label,label,'static',self.tools,self.workspace)

    def test_image_collection_hashes_all_regular_files_and_keeps_loader_facts_separate(self):
        from compat.rootfs_content import read_records
        root=self.tree('root');manifest=self.collect(root,'baseline')
        self.assertEqual(manifest['rootfs_content']['status'],'COMPLETE')
        rows=list(read_records(self.output,manifest['rootfs_content']))
        self.assertEqual(sum(r['type']=='file' and bool(r.get('sha256')) for r in rows),3)
        profile=manifest['loader_profile']
        self.assertEqual(profile['cache']['status'],'COMPLETE')
        self.assertEqual(profile['cache']['entry_count'],1)
        self.assertNotIn('entries',profile['cache'])
        self.assertEqual(profile['config']['configured_cache_dirs'],['/usr/lib'])
        self.assertFalse(manifest['image_loader_environment']['environment_complete'])
        self.assertEqual(manifest['loader_environment'],{})
        self.assertNotIn('default_dirs',manifest['image_loader_environment'])

    def test_missing_or_hwcap_cache_does_not_earn_selection_credit(self):
        root=self.tree('root');(root/'etc/ld.so.cache').write_bytes(new_cache(hwcap=1))
        manifest=self.collect(root,'baseline')
        self.assertFalse(manifest['image_loader_environment']['cache_complete'])
        self.assertIn('LOADER_CACHE_HWCAP_CONTEXT_UNAVAILABLE',manifest['loader_profile']['reason_codes'])
        (root/'etc/ld.so.cache').unlink()
        manifest=self.collect(root,'candidate')
        self.assertEqual(manifest['loader_profile']['cache']['status'],'NOT_APPLICABLE')
        self.assertFalse(manifest['image_loader_environment']['cache_complete'])

    def test_profile_read_error_is_a_named_gap_and_never_uses_host_files(self):
        root=self.tree('root')
        with patch('compat.loader_profile.read_image_bytes',side_effect=PermissionError):
            manifest=self.collect(root,'baseline')
        self.assertEqual(manifest['loader_profile']['status'],'PARTIAL')
        self.assertIn('LOADER_CACHE_READ_FAILED',manifest['loader_profile']['reason_codes'])
        self.assertEqual(manifest['loader_environment'],{})

    def test_content_compare_adds_observations_without_mutating_original_records(self):
        from compat.rootfs_content import compare_manifests
        aroot=self.tree('left');broot=self.tree('right');(broot/'added').write_bytes(b'new')
        a=self.collect(aroot,'baseline');b=self.collect(broot,'candidate');before=copy.deepcopy((a,b))
        summary,findings=compare_manifests(a,b,self.output)
        self.assertEqual((a,b),before)
        self.assertIn('ROOTFS_ENTRY_ADDED',{r['reason_code'] for r in findings})
        self.assertTrue(all(r['status']=='UNKNOWN' for r in findings))
        self.assertEqual(summary['candidate']['counts']['hashed_files'],4)
        self.assertEqual(compare_manifests({'image':{}},{'image':{}},self.output),({},[]))

    def test_hash_configuration_can_disable_collection_and_enforces_a_byte_budget(self):
        from compat.core import validate_config,InputError
        root=self.tree('root');self.config['rootfs_content']['max_hash_bytes']=1
        a=self.collect(root,'baseline')
        self.assertEqual(a['rootfs_content']['status'],'PARTIAL')
        self.assertEqual(a['rootfs_content']['counts']['hashed_files'],0)
        self.config['rootfs_content']['hash_all_files']=False
        b=self.collect(root,'candidate')
        self.assertEqual(b['rootfs_content']['status'],'NOT_REQUESTED')
        self.assertFalse(b['rootfs_content']['detail_files'])
        self.config['rootfs_content']['max_hash_bytes']=True
        with self.assertRaises(InputError):validate_config(self.config)

    def test_manifest_reuse_and_streamed_csvs_restore_both_image_detail_families(self):
        from compat.analysis_detail import restore_details,read_detail
        from compat.core import Tools
        from compat.structured_report import write_csvs
        root=self.tree('root');a=self.collect(root,'baseline')
        destination=self.base/'reuse';destination.mkdir();tools=Tools(destination,self.config)
        restore_details(a,self.output,tools)
        self.assertEqual(read_detail(destination,a['loader_profile']['detail_file'])['cache']['entries'][0]['name'],
                         'libfixture.so.1')
        counts=write_csvs(destination,a,a,tools.artifact_integrity)
        self.assertEqual(counts['structure-loader-cache.csv.gz'],2)
        self.assertEqual(counts['structure-rootfs-files.csv.gz'],2*len(a['filesystem']))
        with gzip.open(destination/'structure-rootfs-files.csv.gz','rt') as stream:
            self.assertIn('sha256',stream.read())

    def test_cli_and_sqlite_keep_image_facts_out_of_installed_elf_provider_tables(self):
        import contextlib,io,json
        from compat.report import save_manifests
        from compat.report_store import Store
        from tizen_compat import main
        a=self.collect(self.tree('root'),'baseline')
        save_manifests(self.output,a,a,artifacts=self.tools.artifact_integrity)
        database=self.base/'index';database.mkdir();store=Store(database,self.output,lambda:None)
        try:
            for side in ('baseline','candidate'):store.read_manifest(side)
            self.assertEqual(store.db.execute("SELECT count(*) FROM analysis_records WHERE kind='loader-cache'").fetchone()[0],2)
            self.assertEqual(store.db.execute('SELECT count(*) FROM raw_elf').fetchone()[0],0)
            self.assertEqual(store.db.execute('PRAGMA foreign_key_check').fetchall(),[])
        finally:store.db.close()
        out=self.base/'cli'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            code=main(['--reuse',str(self.output),'--output',str(out),'--mode','static'])
        self.assertIn(code,(0,1))
        summary=json.loads((out/'run-summary.json').read_text())
        self.assertEqual(summary['rootfs_content']['candidate']['counts']['hashed_files'],3)
        for name in ('summary.md','index.html'):
            text=(out/name).read_text();self.assertIn('cache records',text);self.assertIn('hashed regular files',text)
        self.assertNotIn('&quot;',(out/'summary.md').read_text())
