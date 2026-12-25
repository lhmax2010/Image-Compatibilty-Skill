"""Defensive review invariants using only synthetic workspace-local inputs."""
import io,json,tarfile
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch
from test_framework import Environment
from compat.images import Image

class ReviewSafetyTests(Environment):
    @contextmanager
    def no_outside_link_probe(self):
        original=Path.is_symlink
        def checked(path):
            if not path.is_relative_to(self.base):raise AssertionError('OUTSIDE_IMAGE_PROBE_BLOCKED_BY_FIXTURE')
            return original(path)
        with patch.object(Path,'is_symlink',checked):yield
    def test_s1_absolute_multislash_symlinks_resolve_inside_image(self):
        root=self.base/'root';(root/'etc').mkdir(parents=True);(root/'etc/x').write_bytes(b'image-only')
        image=Image(root,self.workspace,self.tools,'root')
        for i,target in enumerate(('//etc/x','///etc/x')):
            link=root/('alias'+str(i));link.symlink_to(target)
            with self.subTest(case=i),self.no_outside_link_probe():
                resolved=image.resolve('/'+link.name)
                self.assertEqual(resolved,root/'etc/x');self.assertTrue(resolved.is_relative_to(root))
                self.assertEqual(resolved.read_bytes(),b'image-only')
    def tar_link_fixture(self,name,target,via_alias):
        source=self.base/(name+'.tar')
        with tarfile.open(source,'w') as archive:
            info=tarfile.TarInfo('etc/x');raw=b'image-only';info.size=len(raw);archive.addfile(info,io.BytesIO(raw))
            if via_alias:
                info=tarfile.TarInfo('alias');info.type=tarfile.SYMTYPE;info.linkname=target;archive.addfile(info)
            info=tarfile.TarInfo('etc/copied');info.type=tarfile.LNKTYPE;info.linkname='alias' if via_alias else target;archive.addfile(info)
        with self.no_outside_link_probe():image=Image(source,self.workspace,self.tools,name)
        self.assertEqual((image.root/'etc/copied').read_bytes(),b'image-only')
        self.assertTrue(image.resolve('/etc/copied').is_relative_to(image.root))
    def test_s1_tar_link_resolution_cannot_follow_multislash_alias_outside(self):
        for i,target in enumerate(('//etc/x','///etc/x')):
            with self.subTest(case=i):self.tar_link_fixture('indirect'+str(i),target,True)
    def test_s1_tar_absolute_hardlink_targets_remain_root_relative(self):
        for i,target in enumerate(('//etc/x','///etc/x')):
            with self.subTest(case=i):self.tar_link_fixture('direct'+str(i),target,False)
