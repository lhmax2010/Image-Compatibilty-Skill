"""Function/ISA candidates are bounded byte observations, never target execution."""
import unittest
import test_framework


class FunctionTests(unittest.TestCase):
    def geometry(self,machine=40):
        return {'header':{'machine':machine,'type':'DYN'},'sections':[
            {'index':1,'name':'.text','type':'PROGBITS','addr':4096,'offset':128,'size':32,'flags':6}],
            'program_headers':[]}

    def test_stripped_thumb_dynsym_uses_low_bit_and_preserves_unattributed_bytes(self):
        from compat.codegen import function_inventory
        value=function_inventory(self.geometry(),{'status':'ABSENT_STRIPPED'},dynamic=[
            {'name':'fixture','type':'FUNC','section':'1','value':4097,'size':12}])
        self.assertEqual(value['functions'][0]['mode'],'THUMB')
        self.assertEqual(value['functions'][0]['start'],4096)
        self.assertEqual(value['counts']['attributed_bytes'],12)
        self.assertEqual(value['counts']['unattributed_bytes'],20)
        self.assertEqual(value['functions'][0]['source'],'DYNSYM')

    def test_mapping_data_is_not_decoded_and_mode_changes_split_function_ranges(self):
        from compat.codegen import function_inventory
        value=function_inventory(self.geometry(),{'status':'COMPLETE','symbols':[
            {'name':'fixture','type':'FUNC','section':'1','value':4096,'size':32,'defined':True}],
            'mapping_symbols':[{'section':'1','value':4096,'mode':'ARM'},{'section':'1','value':4104,'mode':'DATA'},
                               {'section':'1','value':4112,'mode':'THUMB'}]})
        self.assertEqual([(r['start'],r['end'],r['mode']) for r in value['ranges']],
                         [(4096,4104,'ARM'),(4112,4128,'THUMB')])
        self.assertEqual(value['counts']['mapping_data_bytes'],8)

    def test_missing_mode_is_never_assumed_arm_for_a_stripped_even_address(self):
        from compat.codegen import function_inventory
        value=function_inventory(self.geometry(),{'status':'ABSENT_STRIPPED'},dynamic=[
            {'name':'fixture','type':'FUNC','section':'1','value':4096,'size':12}])
        self.assertEqual(value['counts']['undecoded_mode_unknown_bytes'],12)
        self.assertEqual(value['ranges'],[])

    def test_debug_source_requires_exact_build_identity_and_symtab_wins(self):
        from compat.codegen import function_inventory
        debug={'status':'COMPLETE','build_id':'other','symbols':[
            {'name':'fixture_debug','type':'FUNC','section':'1','value':4097,'size':8,'defined':True}]}
        value=function_inventory(self.geometry(),{'status':'ABSENT_STRIPPED'},debug=debug,build_id='expected')
        self.assertFalse(value['functions'])
        debug['build_id']='expected'
        value=function_inventory(self.geometry(),{'status':'ABSENT_STRIPPED'},debug=debug,build_id='expected')
        self.assertEqual(value['functions'][0]['source'],'MATCHED_DEBUG_SYMTAB')
        primary=debug|{'symbols':[debug['symbols'][0]|{'name':'fixture_main'}]}
        value=function_inventory(self.geometry(),primary,debug=debug,build_id='expected')
        self.assertEqual([r['name'] for r in value['functions']],['fixture_main'])

    def test_alias_ranges_are_counted_once_and_out_of_section_ranges_are_rejected(self):
        from compat.codegen import function_inventory
        symbols=[{'name':name,'type':'FUNC','section':'1','value':4097,'size':12,'defined':True} for name in ('fixture_a','fixture_b')]
        symbols.append(symbols[0]|{'name':'outside','value':4127,'size':16})
        value=function_inventory(self.geometry(),{'status':'COMPLETE','symbols':symbols})
        self.assertEqual(value['counts']['attributed_bytes'],12)
        self.assertIn('FUNCTION_RANGE_OUTSIDE_EXEC_SECTION',value['reason_codes'])
        self.assertEqual(len(value['functions']),2)

    def test_streamed_disassembly_separates_unknown_bytes_and_isa_candidates(self):
        from compat.codegen import DisassemblySink
        sink=DisassemblySink([{'start':4096,'end':4112,'mode':'THUMB'}],{'idiv':False,'neon':False})
        text=b'    1000: fb91 f0f2     sdiv r0, r1, r2\n    1004: ef20 0840     vadd.i32 q0, q0, q0\n    1008: ffff ffff     <unknown>\n'
        for start in range(0,len(text),7):sink.write(text[start:start+7])
        sink.finish()
        self.assertEqual(sink.counts['decoded_bytes'],8)
        self.assertEqual(sink.counts['decode_failed_bytes'],4)
        self.assertEqual({r['feature'] for r in sink.candidates},{'idiv','neon'})
        self.assertTrue(all(r['guard_status']=='NOT_VERIFIED' for r in sink.candidates))
        self.assertEqual(sink.tell(),len(text))
        self.assertFalse(hasattr(sink,'disassembly'))

    def test_unknown_target_profile_does_not_turn_instruction_features_into_confirmed_risks(self):
        from compat.codegen import DisassemblySink
        sink=DisassemblySink([{'start':4096,'end':4100,'mode':'ARM'}],{})
        sink.write(b'1000: e710f110 sdiv r0, r0, r1\n');sink.finish()
        self.assertFalse(sink.candidates)
        self.assertEqual(sink.counts['decoded_bytes'],4)

    def test_line_and_candidate_limits_produce_explicit_partial_reasons(self):
        from compat.codegen import DisassemblySink
        sink=DisassemblySink([{'start':4096,'end':4100,'mode':'ARM'}],{'idiv':False},line_limit=16)
        sink.write(b'x'*40+b'\n');sink.finish()
        self.assertIn('CODEGEN_LINE_BUDGET_EXCEEDED',sink.reason_codes)


class StreamControllerTests(test_framework.Environment):
    def test_host_stream_is_hashed_but_full_disassembly_is_not_saved(self):
        import hashlib,sys
        from compat.codegen import DisassemblySink,stream_disassembly
        payload='1000: e710f110  sdiv r0, r0, r1\n'
        sink=DisassemblySink([{'start':4096,'end':4100,'mode':'ARM'}],{'idiv':False})
        result=stream_disassembly(self.tools,[sys.executable,'-c','print('+repr(payload)+',end="")'],sink,timeout=5,limit=1024)
        self.assertEqual(result['returncode'],0)
        self.assertEqual(result['local_process_group_status'],'VERIFIED')
        self.assertEqual(result['stdout_sha256'],hashlib.sha256(payload.encode()).hexdigest())
        self.assertEqual(sink.counts['decoded_bytes'],4)
        self.assertTrue(all(payload.encode() not in p.read_bytes() for p in self.output.rglob('*') if p.is_file()))

    def test_timeout_and_output_limit_reap_the_host_reader_and_keep_partial_observations(self):
        import sys
        from compat.codegen import DisassemblySink,stream_disassembly
        for code,timeout,limit,expected in [('import time;time.sleep(2)',.05,1024,'TOOL_TIMEOUT'),
                ('print("x"*4000)',5,256,'OUTPUT_LIMIT')]:
            sink=DisassemblySink([],{},line_limit=64)
            result=stream_disassembly(self.tools,[sys.executable,'-c',code],sink,timeout=timeout,limit=limit)
            self.assertEqual(result['reason_code'],expected)
            self.assertNotEqual(result['returncode'],0)
            self.assertEqual(result['local_process_group_status'],'VERIFIED')
            self.assertLessEqual(result['stdout_bytes']+result['stderr_bytes'],limit)
