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
            return self.manifest(provider,consumer)|{'filesystem_path_inventory_complete':True}
        a,b = side('s'),side('other')
        self.write_inputs(a,b)
        rc,out = self.replay('img')
        self.assertIn(rc,(0,1))
        stats = json.loads((out/'run-summary.json').read_text())['statistics']['requirements']
        self.assertEqual(stats['scope'],'IMAGE_AVAILABLE_SET')
        self.assertEqual(stats['by_kind']['VERSIONED_IMPORT'],dict(satisfied=0,failed=1,unknown=1))
        self.assertEqual(stats['by_reason']['ALSO_UNSATISFIED_IN_BASELINE'],1)
        self.config['loader']['environments'] = dict(baseline={'model':'glibc'},candidate={'model':'glibc'})
        self.assertEqual(image_requirements(a,b,self.config,None,None),(None,[]))

    def test_t_img_runtime_closure(self):
        names = ['libstdc++.so.6','libc++.so.1']
        m = self.manifest(elf('/app',needed=names),*(elf('/'+n,type='DYN',soname=n) for n in names))
        m['filesystem_path_inventory_complete'] = True
        summary,_,_ = runtime_summary(m,m,self.config,None,TestScope(self.config))
        self.assertEqual(summary['scope'],'IMAGE_AVAILABLE_SET')
        self.assertEqual(summary['mixed']['MIXED_CXX_RUNTIME']['candidate'],1)
