"""Exact namespace capability admission; fabricated observations, no target code."""
import copy
import errno
import json
from pathlib import Path
from unittest.mock import patch

from test_framework import Environment
from compat.flash import PreparationError
from compat.extractor_capability import validate_observation,admit_dac,CAP_FIELDS


def observation():
    return {key:'0000000000000002' for key in CAP_FIELDS}|{'NoNewPrivs':1,'dac_create':True,'readonly_errno':errno.EROFS}


class CapabilityTests(Environment):
    def setUp(self):
        super().setUp();self.fake=self.base/'argv-only-bwrap';self.fake.write_bytes(b'fixture');self.fake.chmod(0o755)
        self.config['tools']['bwrap']=str(self.fake);self.work=self.base/'work';self.work.mkdir()

    def test_only_dac_is_accepted_and_uid_mapping_is_not_changed(self):
        self.assertEqual(validate_observation(observation()),observation())
        value=observation();value['CapInh']=value['CapAmb']='0000000000000000'
        self.assertEqual(validate_observation(value),value)

    def test_missing_or_additional_capability_fails_closed(self):
        for field in CAP_FIELDS:
            for mask in ('0000000000000004','0000000000000006'):
                value=observation();value[field]=mask
                with self.subTest(field=field,mask=mask),self.assertRaisesRegex(PreparationError,'EXTRACTOR_CAPABILITY_UNAVAILABLE'):
                    validate_observation(value)
        for field in ('CapPrm','CapEff','CapBnd'):
            value=observation();value[field]='0000000000000000'
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_CAPABILITY_UNAVAILABLE'):validate_observation(value)

    def test_nnp_dac_and_readonly_proofs_are_all_required(self):
        for field,value in (('NoNewPrivs',0),('NoNewPrivs',True),('dac_create',False),('readonly_errno',0),('readonly_errno',errno.EACCES)):
            data=observation();data[field]=value
            with self.subTest(field=field),self.assertRaisesRegex(PreparationError,'EXTRACTOR_CAPABILITY_UNAVAILABLE'):
                validate_observation(data)
        for value in ({},None,{'CapEff':'2'}):
            with self.assertRaisesRegex(PreparationError,'EXTRACTOR_CAPABILITY_UNAVAILABLE'):validate_observation(value)

    def test_dac_argv_adds_exactly_one_capability_after_drop_all(self):
        from compat.trusted_extractor import sandbox
        root=self.base/'bootstrap';root.mkdir()
        plain=sandbox(root,'/fixture',[],self.work,self.tools)
        selected=sandbox(root,'/fixture',[],self.work,self.tools,dac_override=True)
        index=selected.index('--cap-add');self.assertEqual(selected[index:index+2],['--cap-add','CAP_DAC_OVERRIDE'])
        self.assertEqual(selected[:index]+selected[index+2:],plain)
        self.assertEqual(selected[index-2:index],['--cap-drop','ALL']);self.assertNotIn('--uid',selected)
        self.assertEqual(selected.count('--cap-add'),1)

    def test_failed_probe_and_unverified_cleanup_refuse_extraction(self):
        value=observation()
        for code,error,cleanup,data in ((0,'','NOT_VERIFIED',value),(0,'timeout','VERIFIED',value),
                                        (1,'','VERIFIED',value),(0,'','VERIFIED',value|{'CapEff':'0000000000000000'})):
            def capture(argv,env,out,err,timeout,limit,cwd=None,**kw):
                out.write(json.dumps(data).encode());return code,error,cleanup
            record={}
            with patch('compat.core.Tools.capture_bounded',side_effect=capture),self.assertRaisesRegex(PreparationError,'EXTRACTOR_CAPABILITY_UNAVAILABLE'):
                admit_dac(self.work,self.tools,b'fixture',record=record)
            self.assertEqual(record['capability_admission']['status'],'NOT_VERIFIED')
            self.assertEqual(list(self.work.iterdir()),[])
