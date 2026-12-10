"""Session cache admission is read-only; these are host synthetic fixtures."""
import os
import subprocess
from test_framework import Environment, SKILL
from compat import device_launch, device_protocol


class CacheLayoutTests(Environment):
    def probe(self, *, uid='0', exists=True, symlink=False, mount='rw,relatime'):
        tree=self.base/('case-'+str(len(list(self.base.iterdir()))));tree.mkdir()
        cache=tree/'cache'
        if exists:cache.mkdir()
        if symlink:
            cache.rmdir();cache.symlink_to(tree,target_is_directory=True)
        fake=tree/'bin';fake.mkdir()
        for name,body in {'id':'printf "%s\\n" "$FIXTURE_UID"',
                          'stat':'printf "%s\\n" "$FIXTURE_UID"',
                          'awk':'printf "%s\\n" "$FIXTURE_MOUNT"'}.items():
            p=fake/name;p.write_text('#!/bin/sh\n'+body+'\n');p.chmod(0o755)
        # Project only the base path into a host fixture; no HOME modification,
        # actual root identity, mount, target code or device access is involved.
        code=device_launch.SESSION_CACHE.replace('b="$HOME/.cache"','b="$FIXTURE_CACHE"')
        before=sorted(str(p.relative_to(tree)) for p in tree.rglob('*'))
        p=subprocess.run(['/bin/sh','-c',code],capture_output=True,text=True,timeout=3,
            env=os.environ|{'PATH':str(fake)+os.pathsep+os.environ.get('PATH',''),
                'FIXTURE_UID':uid,'FIXTURE_MOUNT':mount,'FIXTURE_CACHE':str(cache)})
        self.assertEqual(sorted(str(p.relative_to(tree)) for p in tree.rglob('*')),before)
        return p

    def test_root_cache_owned_by_session_accepted(self):
        p=self.probe();self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('SESSION_UID_CLASS=ROOT\n',p.stdout)
        self.assertIn('SCRATCH_BASE_CLASS=SESSION_CACHE\n',p.stdout)

    def test_missing_cache_creates_nothing_and_never_falls_back(self):
        p=self.probe(exists=False);self.assertEqual(p.returncode,3)
        self.assertIn('SCRATCH_BASE_UNAVAILABLE',p.stdout)
        self.assertNotIn('/tmp',device_launch.SESSION_CACHE)
        self.assertNotIn('mkdir',device_launch.SESSION_CACHE)

    def test_symlink_or_noexec_cache_rejected(self):
        for kw in ({'symlink':True},{'mount':'rw,noexec'},{'mount':'ro'}):
            with self.subTest(**kw):
                p=self.probe(**kw);self.assertEqual(p.returncode,3)
                self.assertIn('SCRATCH_BASE_UNAVAILABLE',p.stdout)

    def test_nonroot_cache_preserves_base_output(self):
        p=self.probe(uid='1000');self.assertEqual(p.returncode,0,p.stderr)
        self.assertIn('SESSION_UID_CLASS=NON_ROOT\n',p.stdout)
        self.assertIn('BASE=',p.stdout);self.assertIn('MOUNT=rw,relatime\n',p.stdout)

    def test_post_drop_fixed_operations_have_no_scratch_or_home(self):
        for name in ('ADMIT','INVENTORY','IDENTITY','CPU','LOADER_LIST','LOADER_RELOCATE'):
            text=getattr(device_protocol,name)
            self.assertNotIn('scratch',text,name);self.assertNotIn('$HOME',text,name)
        self.assertNotIn('$HOME',device_launch.MEASURE)
        self.assertNotIn('scratch',device_launch.MEASURE)
        source=(SKILL/'assets/device/zero_caps.c').read_text()
        self.assertLess(source.index('call(NR_CHDIR,'),source.index('call(NR_SETGROUPS,'))
        self.assertLess(source.index('call(NR_CHDIR,'),source.index('call(NR_SETRESUID,'))
