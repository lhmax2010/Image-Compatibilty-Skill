import io
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_static_fixes import elf
from compat.release_plan import create


class BatchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)

    def archive(self,name,data=b'fixture',member='etc/config'):
        path = self.base/(name+'.tar')
        with tarfile.open(path,'w') as tar:
            info = tarfile.TarInfo(member)
            info.size = len(data)
            tar.addfile(info,io.BytesIO(data))
        return str(path)

    def test_t_plan(self):
        ok = self.archive('both')
        missing = self.archive('one')
        unsupported = self.archive('unsupported',member='rootfs.img')
        sources = {'baseline':[ok,missing,unsupported],'candidate':[ok,unsupported]}
        p = create(sources,self.base/'plan',self.base)
        self.assertEqual([r['status'] for r in p['pairs']],['READY','BLOCKED','BLOCKED'])
        with patch('compat.release_plan.shutil.disk_usage') as usage:
            usage.return_value.free = 1
            self.assertEqual(create(sources,self.base/'low',self.base)['pairs'][0]['status'],'BLOCKED')
