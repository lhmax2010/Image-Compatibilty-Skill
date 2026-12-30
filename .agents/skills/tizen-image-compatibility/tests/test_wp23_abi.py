"""Shared provider/loader/pairing ABI identity; fabricated metadata only."""
import copy
from test_framework import Environment
from test_static_fixes import elf, symbol
from compat.elf import abi_key, target_abi_matches
from compat.repository import object_pairs
from compat.repository_pairing import indices, abi_key as repository_key
from compat.requirements import Providers, check_available_set, identical_provider


def arm(path='/lib/fixture.so', flags='0x5000400', **kw):
    return elf(path, machine='ARM', **{'class':'ELF32'}, flags=flags,
               type='DYN', soname='fixture.so', package_path=path, **kw)


class AbiIdentityTests(Environment):
    def test_same_soname_hard_and_soft_providers_do_not_satisfy_each_other(self):
        hard,soft=arm(exports=[symbol('api')]),arm(flags='0x5000200')
        key=abi_key(hard);index=Providers([soft])
        for req in (('DT_NEEDED','fixture.so',None,None,False),
                    ('UNVERSIONED_IMPORT',None,None,'api',False)):
            self.assertNotEqual(index.evaluate(key,['fixture.so'],req),'SATISFIED')
        self.assertFalse(target_abi_matches(hard,soft))
        self.assertEqual(Providers([hard]).evaluate(key,[],('DT_NEEDED','fixture.so',None,None,False)),'SATISFIED')

    def test_unknown_or_conflicting_provider_cannot_prove_satisfaction(self):
        good=arm(exports=[symbol('api')]);req=('DT_NEEDED','fixture.so',None,None,False)
        for flags in ('0x5000000','0x5000600','0x400'):
            unknown=arm('/lib/unknown',flags=flags)
            for objects in ([unknown],[good,unknown]):
                p=Providers(objects)
                self.assertEqual(p.evaluate(abi_key(good),['fixture.so'],req),'INCOMPLETE')
                self.assertEqual(p.evaluate(abi_key(good),['fixture.so'],('UNVERSIONED_IMPORT',None,None,'api',False)),'INCOMPLETE')
            self.assertFalse(target_abi_matches(good,unknown))

    def test_unknown_consumer_is_unknown_not_satisfied(self):
        old=arm('/bin/fixture',flags='0x5000000',needed=['fixture.so'])
        records={old['path']:old};owners={old['path']:('fixture','synthetic')}
        summary,findings=check_available_set([records,records],owners,{old['path']:old['path']},[True,True])
        self.assertTrue(findings);self.assertTrue(all(f['status']=='UNKNOWN' for f in findings))
        self.assertEqual(summary['by_kind']['CONSUMER_INVENTORY']['satisfied'],0)

    def test_unknown_candidate_provider_is_unknown_even_when_inventory_complete(self):
        consumer=arm('/bin/fixture',needed=['fixture.so']);provider=arm()
        a={o['path']:o for o in (consumer,provider)}
        b={**a,provider['path']:arm(flags='0x5000000')}
        owners={p:('fixture','synthetic') for p in a}
        _,findings=check_available_set([a,b],owners,{p:p for p in a},[True,True])
        reqs=[f for f in findings if f.get('kind')=='DT_NEEDED']
        self.assertTrue(reqs);self.assertTrue(all(f['status']=='UNKNOWN' for f in reqs))

    def test_arm_attributes_and_eabi_share_one_identity_across_matchers(self):
        hard=arm();attrs=arm(flags='0x5000000',arm_attributes={'Tag_ABI_VFP_args':'VFP registers'})
        self.assertEqual(abi_key(hard),repository_key(attrs));self.assertTrue(target_abi_matches(hard,attrs))
        attrs['flags']='0x4000000'
        self.assertFalse(target_abi_matches(hard,attrs))

    def test_non_arm_keys_and_requirements_unchanged(self):
        obj=elf('/lib/fixture',soname='fixture.so',exports=[symbol('api')])
        self.assertEqual(abi_key(obj),tuple(obj[k] for k in ('class','machine','endianness')))
        changed=obj|{'arm_abi':{'float':'soft','conflict':True}}
        self.assertTrue(target_abi_matches(obj,changed))
        self.assertEqual(Providers([obj]).evaluate(abi_key(obj),[],('DT_NEEDED','fixture.so',None,None,False)),'SATISFIED')

    def test_repository_fallbacks_use_full_abi_but_explicit_paths_stay_pairs(self):
        left=arm('/old/fixture');soft=arm('/new/fixture',flags='0x5000200')
        for peer in (soft,soft|{'flags':'0x5000000'}):
            rows=list(object_pairs([left],[peer]));self.assertEqual(len(rows),2)
            self.assertNotEqual(rows[0][0],'VERIFIED_UNIQUE_SONAME')
        hard=arm('/new/fixture');self.assertEqual(list(object_pairs([left],[hard]))[0][0],'VERIFIED_UNIQUE_SONAME')
        rows=list(object_pairs([left],[soft|{'package_path':left['package_path']}]))
        self.assertEqual(rows[0][0],'PATH')
        paths,_=indices([soft]);self.assertNotIn((soft['package_path'],*abi_key(left)),paths)

    def test_byte_identical_shortcut_cannot_hide_unknown_abi_alternative(self):
        good=arm(sha256='a'*64);left=Providers([good]);right=Providers([good,arm('/unknown',flags='0x5000000')])
        self.assertFalse(identical_provider(left,right,abi_key(good),[],('DT_NEEDED','fixture.so',None,None,False)))
