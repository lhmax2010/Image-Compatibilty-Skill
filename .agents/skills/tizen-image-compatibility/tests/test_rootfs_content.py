"""Whole-tree byte evidence remains separate from runtime and security scope."""
import hashlib
import stat
from unittest.mock import patch
from test_framework import Environment


class RootfsContentTests(Environment):
    def fixture(self):
        root=self.base/'root';root.mkdir();(root/'first').write_bytes(b'abc');(root/'empty').write_bytes(b'')
        records=[{'path':'/first','type':'file','size':3,'mode':'0644'},
                 {'path':'/empty','type':'file','size':0,'mode':'0644'}]
        return root,records

    def test_all_regular_files_are_hashed_in_bounded_pages_without_changing_input_modes(self):
        from compat.rootfs_content import inventory,read_records
        root,entries=self.fixture();before={p.name:(p.read_bytes(),stat.S_IMODE(p.stat().st_mode)) for p in root.iterdir()}
        result=inventory(root,entries,self.tools,path_inventory_complete=True,max_bytes=10,chunk_size=1)
        self.assertEqual(result['status'],'COMPLETE');self.assertEqual(result['counts']['hashed_files'],2)
        self.assertEqual(len(result['detail_files']),2)
        values={r['path']:r for r in read_records(self.output,result)}
        self.assertEqual(values['/first']['sha256'],hashlib.sha256(b'abc').hexdigest())
        self.assertEqual(values['/empty']['sha256'],hashlib.sha256(b'').hexdigest())
        self.assertEqual(before,{p.name:(p.read_bytes(),stat.S_IMODE(p.stat().st_mode)) for p in root.iterdir()})

    def test_hash_budget_and_unreadable_files_keep_observed_metadata_and_named_gaps(self):
        from compat.rootfs_content import inventory,read_records
        root,entries=self.fixture()
        result=inventory(root,entries,self.tools,path_inventory_complete=True,max_bytes=2)
        self.assertEqual(result['status'],'PARTIAL');self.assertEqual(result['counts']['unmeasured_files'],1)
        rows=list(read_records(self.output,result))
        self.assertIn('ROOTFS_HASH_BUDGET_EXCEEDED',{r.get('reason_code') for r in rows})
        with patch('compat.rootfs_content.hash_regular',side_effect=PermissionError):
            result=inventory(root,entries,self.tools,path_inventory_complete=True,max_bytes=10)
        self.assertEqual(result['counts']['unmeasured_files'],2)
        self.assertIn('ROOTFS_FILE_UNREADABLE',result['reason_codes'])

    def test_symlink_or_parent_escape_is_not_followed_as_a_regular_file(self):
        from compat.rootfs_content import inventory
        root,entries=self.fixture();outside=self.base/'outside';outside.mkdir();(outside/'file').write_bytes(b'private')
        (root/'escape').symlink_to(outside,target_is_directory=True)
        entries=[{'path':'/escape/file','type':'file','size':7}]
        result=inventory(root,entries,self.tools,path_inventory_complete=True,max_bytes=20)
        self.assertEqual(result['status'],'PARTIAL');self.assertEqual(result['counts']['hashed_files'],0)

    def test_added_changed_type_and_move_candidates_are_additional_unknown_observations(self):
        from compat.rootfs_content import compare_content
        a={'/same':{'path':'/same','type':'file','sha256':'a','size':1},
           '/old':{'path':'/old','type':'file','sha256':'b','size':1},
           '/kind':{'path':'/kind','type':'file','sha256':'c','size':1}}
        b={'/same':{'path':'/same','type':'file','sha256':'d','size':1},
           '/new':{'path':'/new','type':'file','sha256':'b','size':1},
           '/kind':{'path':'/kind','type':'symlink','target':'/same'}}
        rows=compare_content(a,b,baseline_complete=True,candidate_complete=True)
        reasons={r['reason_code'] for r in rows}
        self.assertTrue({'ROOTFS_ENTRY_ADDED','ROOTFS_CONTENT_CHANGED','ROOTFS_TYPE_CHANGED','ROOTFS_CONTENT_MOVED_CANDIDATE'}<=reasons)
        self.assertTrue(all(r['status']=='UNKNOWN' for r in rows))
        self.assertEqual(a['/same']['sha256'],'a')

    def test_partial_path_inventory_cannot_prove_absence(self):
        from compat.rootfs_content import compare_content
        a={'/old':{'path':'/old','type':'file','sha256':'a'}}
        rows=compare_content(a,{},baseline_complete=True,candidate_complete=False)
        self.assertTrue(rows)
        self.assertTrue(all(r['reason_code']=='ROOTFS_PATH_UNOBSERVED' and r['status']=='UNKNOWN' for r in rows))
