"""Bounded ARM/Thumb function observations never prove runtime protection."""
import copy
import shutil
import subprocess
from test_framework import Environment


class FunctionObservationTests(Environment):
    def functions(self):return [dict(name=n,section='1',start=4096,end=4112,size=16) for n in ('sample.constprop.2','sample_alias')]

    def test_classes_aliases_tags_and_full_byte_accounting(self):
        from compat.function_observations import Observer,tags
        o=Observer(self.functions())
        for i,(mnemonic,operands) in enumerate([('ldr','r0, [r1]'),('str','r0, [r1]'),('bl','<__stack_chk_fail@plt>'),('bx','lr')]):o.feed('1',4096+4*i,4,mnemonic,operands,True,[])
        out=o.finish(decoder_complete=True);s=out['function_statistics'][0]
        self.assertEqual(s['status'],'COMPLETE');self.assertTrue(s['stack_protector_reference']);self.assertEqual(sum(s['instruction_classes'].values()),4)
        self.assertEqual(len(out['same_address_alias_groups']),1)
        self.assertEqual(out['same_address_alias_groups'][0]['evidence_level'],'ICF_CANDIDATE_NOT_PROVEN')
        self.assertEqual(tags('sample.isra.1.part.2.cold.lto_priv.3'),['CLONE','COLD_OUTLINE_HINT','INTERPROCEDURAL_CLONE','LTO_PRIVATE','PARTIAL_OUTLINE_HINT'])

    def test_budgets_overlap_and_partial_decode_do_not_prove_absence(self):
        from compat.function_observations import Observer
        fs=self.functions()+[dict(name='overlap',section='1',start=4100,end=4116,size=16)]
        o=Observer(fs,limit=1);o.feed('1',4096,4,'mov','r0,r0',True,[])
        result=o.finish(decoder_complete=False);s=result['function_statistics'][0]
        self.assertEqual(s['status'],'PARTIAL');self.assertIsNone(s['stack_protector_reference']);self.assertGreater(result['deferred_functions'],0)
        limited=Observer(self.functions(),instruction_limit=1)
        for address in range(4096,4112,4):limited.feed('1',address,4,'mov','r0,r0',True,[])
        bounded=limited.finish(decoder_complete=True,total_instructions=4)
        self.assertEqual(bounded['deferred_instructions'],3);self.assertIsNone(bounded['function_statistics'][0]['stack_protector_reference'])
        o=Observer(fs);o.feed('1',4100,4,'mov','r0,r0',True,[])
        self.assertTrue(all(s['status']=='PARTIAL' for s in o.finish(decoder_complete=True)['function_statistics']))

    def test_sink_attributes_features_without_changing_old_decode_counts(self):
        from compat.function_observations import Observer
        from compat.codegen import DisassemblySink
        o=Observer(self.functions());ranges=[dict(section='1',start=4096,end=4112,mode='ARM')]
        a=DisassemblySink(ranges,{});b=DisassemblySink(ranges,{},function_observer=o)
        text=b'1000: e710f110  sdiv r0, r1, r2\n1004: e12fff1e  bx lr\n'
        a.write(text);b.write(text);a.finish();b.finish()
        self.assertEqual(a.counts,b.counts);self.assertEqual(a.feature_observations,b.feature_observations)
        self.assertEqual(o.finish(decoder_complete=True)['function_statistics'][0]['features'],{'idiv':1})

    def test_protector_observation_needs_complete_paired_bodies(self):
        from compat.function_observations import risk
        before=dict(status='COMPLETE',stack_protector_reference=True);after=dict(status='COMPLETE',stack_protector_reference=False)
        x=risk('sample',before,after);self.assertEqual(x['status'],'UNKNOWN');self.assertEqual(x['severity'],'LOW')
        self.assertIsNone(risk('sample',before,after|{'status':'PARTIAL'}));self.assertIsNone(risk('sample',{},after))

    def test_real_arm_thumb_assembly_when_tools_available(self):
        clang=shutil.which('clang');dump=shutil.which('llvm-objdump')
        if not clang or not dump:self.skipTest('Optional real ARM/Thumb fixture requires Clang and llvm-objdump; text-shaped controls still run')
        for thumb in (False,True):
            source=self.base/('thumb.s' if thumb else 'arm.s');obj=source.with_suffix('.o')
            source.write_text('.syntax unified\n'+('.thumb\n.thumb_func\n' if thumb else '.arm\n')+'.globl sample\n.type sample,%function\nsample:\n mov r0,#1\n bx lr\n.size sample,.-sample\n')
            subprocess.run([clang,'--target=armv7a-linux-gnueabi','-c',str(source),'-o',str(obj)],check=True,capture_output=True)
            p=subprocess.run([dump,'-d',str(obj)],check=True,capture_output=True);self.assertIn(b'sample',p.stdout)
