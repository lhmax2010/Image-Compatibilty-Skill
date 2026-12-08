"""Target cache/config facts never substitute for process or host state."""
import struct
import unittest
import test_framework


def new_cache(*,endian='<',hwcap=0):
    magic=b'glibc-ld.so.cache1.1';name=b'libfixture.so.1\0';path=b'/usr/lib/libfixture.so.1\0'
    header=magic+struct.pack(endian+'II',1,len(name)+len(path))+bytes([2 if endian=='<' else 3])+bytes(3)+struct.pack(endian+'IIII',0,0,0,0)
    return header+struct.pack(endian+'iIIIQ',3,72,72+len(name),0,hwcap)+name+path


def old_cache():
    name=b'libfixture.so.1\0';path=b'/usr/lib/libfixture.so.1\0'
    return b'ld.so-1.7.0'+b'\0'+struct.pack('<I',1)+struct.pack('<iII',3,0,len(name))+name+path


class LoaderProfileTests(unittest.TestCase):
    def test_directory_alias_expansion_is_bounded_and_keeps_original_inventory(self):
        from compat.loader_profile import aliased_inventory
        paths=['/actual/one.conf','/actual/two.conf']
        expanded,reasons=aliased_inventory(paths,[('/alias','/actual')],max_extra=1)
        self.assertTrue(set(paths)<=expanded)
        self.assertIn('LOADER_CONFIG_ALIAS_BUDGET_EXCEEDED',reasons)
        expanded,reasons=aliased_inventory(paths,[('/alias','/actual')])
        self.assertEqual(len(expanded),4);self.assertFalse(reasons)
        self.assertEqual(len(paths),2)
    def test_new_cache_little_and_big_endian_keep_entry_identity_and_bounds(self):
        from compat.loader_profile import parse_cache
        for endian,byteorder in (('<','little'),('>','big')):
            parsed=parse_cache(new_cache(endian=endian),byteorder=byteorder)
            self.assertEqual(parsed['status'],'COMPLETE')
            self.assertEqual(parsed['entries'][0]['name'],'libfixture.so.1')
            self.assertEqual(parsed['entries'][0]['path'],'/usr/lib/libfixture.so.1')
            self.assertEqual(parsed['format'],'NEW_1_1')
        self.assertNotEqual(parse_cache(new_cache(endian='>'),byteorder='little')['status'],'COMPLETE')

    def test_old_and_compat_cache_indices_are_not_treated_as_new_absolute_offsets(self):
        from compat.loader_profile import parse_cache
        parsed=parse_cache(old_cache(),byteorder='little')
        self.assertEqual(parsed['status'],'COMPLETE');self.assertEqual(parsed['format'],'OLD_1_7')
        old_header=b'ld.so-1.7.0'+b'\0'+struct.pack('<I',1)+struct.pack('<iII',3,4+72,4+72+len(b'libfixture.so.1\0'))
        compat=old_header+bytes(4)+new_cache()
        parsed=parse_cache(compat,byteorder='little')
        self.assertEqual(parsed['status'],'COMPLETE');self.assertEqual(parsed['format'],'COMPAT_NEW_1_1')
        self.assertEqual(parsed['entries'][0]['path'],'/usr/lib/libfixture.so.1')

    def test_malformed_offsets_truncation_limits_and_hwcap_do_not_grant_selection_credit(self):
        from compat.loader_profile import parse_cache
        for data in (new_cache()[:-1],b'unknown cache',new_cache()[:48]):
            self.assertNotEqual(parse_cache(data,byteorder='little')['status'],'COMPLETE')
        self.assertNotEqual(parse_cache(new_cache(),byteorder='little',max_entries=0)['status'],'COMPLETE')
        parsed=parse_cache(new_cache(hwcap=1),byteorder='little')
        self.assertFalse(parsed['selection_complete'])
        self.assertIn('LOADER_CACHE_HWCAP_CONTEXT_UNAVAILABLE',parsed['reason_codes'])

    def test_config_includes_are_sorted_and_confined_to_target_inventory(self):
        from compat.loader_profile import parse_config
        files={'/etc/ld.so.conf':b'include /etc/ld.so.conf.d/*.conf\n/usr/lib\n',
               '/etc/ld.so.conf.d/z.conf':b'/vendor/lib\n','/etc/ld.so.conf.d/a.conf':b'/opt/lib # comment\n',
               '/etc/ld.so.conf.d/nested/not-selected.conf':b'/wrong/lib\n'}
        parsed=parse_config(files.get,list(files),path_inventory_complete=True)
        self.assertEqual(parsed['status'],'COMPLETE')
        self.assertEqual(parsed['configured_cache_dirs'],['/opt/lib','/vendor/lib','/usr/lib'])
        self.assertNotIn('/wrong/lib',parsed['configured_cache_dirs'])

    def test_cycles_missing_files_unsupported_directives_and_input_gaps_stay_partial(self):
        from compat.loader_profile import parse_config
        cases=({'/etc/ld.so.conf':b'include /etc/ld.so.conf\n'},
               {'/etc/ld.so.conf':b'hwcap 1 feature\n'},
               {'/etc/ld.so.conf':b'include /etc/missing.conf\n'})
        for files in cases:
            parsed=parse_config(files.get,list(files),path_inventory_complete=True)
            self.assertEqual(parsed['status'],'PARTIAL');self.assertTrue(parsed['reason_codes'])
        parsed=parse_config(lambda _:None,[],path_inventory_complete=False)
        self.assertEqual(parsed['status'],'PARTIAL')

    def test_complete_image_profile_never_invents_process_context_or_default_dirs(self):
        from compat.loader_profile import derived_environment
        profile={'status':'COMPLETE','config':{'configured_cache_dirs':['/opt/lib']},
                 'cache':{'status':'COMPLETE','selection_complete':True,'entries':[{
                     'name':'libfixture.so.1','path':'/opt/lib/libfixture.so.1','flags':3,'hwcap':0}]}}
        derived=derived_environment({},profile)
        self.assertIs(derived['environment_complete'],False)
        self.assertNotIn('/opt/lib',derived.get('default_dirs',[]))
        self.assertNotIn('symbol_scope',derived);self.assertNotIn('namespace',derived)
        trusted={'model':'glibc','environment_complete':True,'default_dirs':['/lib'],
                 'symbol_scope':'startup','namespace':'base','cache_complete':False}
        result=derived_environment(trusted,profile)
        self.assertTrue(result['cache_complete']);self.assertEqual(result['default_dirs'],['/lib'])
        self.assertEqual(result['cache']['libfixture.so.1'],['/opt/lib/libfixture.so.1'])
        self.assertFalse(trusted['cache_complete'])
