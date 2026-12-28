from test_wp21_support import ReplacementFixture
from test_static_fixes import elf
from compat.replacement_kernel import kernel,config_observation
class KernelCompilerTests(ReplacementFixture):
    def manifest(self,enabled=True):
        return {'kernel':[{'path':'/boot/config','normalized':'CONFIG_CC_IS_CLANG=y\nCONFIG_LTO_CLANG=y\n'+('CONFIG_CFI_CLANG=y' if enabled else '# CONFIG_CFI_CLANG is not set')}],
            'elf_objects':[elf('/lib/modules/demo.ko',type='REL',build_evidence={'observed':[{'role':'compiler','family':'GCC','source':'ELF_COMMENT'}]})]}
    def test_cfi_config_and_different_module_comment_produce_unknown_high(self):
        a,b=self.manifest(False),self.manifest();rows,findings=kernel(a,b,self.config,self.output,None)
        self.assertEqual(len(findings),1);self.assertEqual(findings[0]['reason_code'],'KERNEL_MODULE_CFI_RISK');self.assertEqual(findings[0]['status'],'UNKNOWN')
        self.assertTrue(next(r for r in rows if r.get('key')=='CONFIG_CFI_CLANG')['changed'])
    def test_no_cfi_or_missing_comment_does_not_infer_compiler(self):
        a=self.manifest(False);self.assertEqual(kernel(a,a,self.config,self.output,None)[1],[])
        a=self.manifest();a['elf_objects'][0]['build_evidence']={};self.assertEqual(kernel(a,a,self.config,self.output,None)[1],[])
    def test_multiple_kernel_configs_and_missing_flags_remain_unknown(self):
        a=self.manifest();a['kernel'].append(dict(a['kernel'][0],path='/boot/config-other'))
        self.assertEqual(config_observation(a)['status'],'NOT_VERIFIED');self.assertEqual(kernel(a,a,self.config,self.output,None)[1],[])
        self.assertEqual(config_observation({})['status'],'NOT_EXECUTED')
