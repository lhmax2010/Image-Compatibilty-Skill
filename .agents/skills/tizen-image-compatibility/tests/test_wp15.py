"""Final-development regressions using only synthetic host tools and image data."""
import copy
import json
from pathlib import Path
from unittest.mock import patch

from test_framework import Environment
from compat.core import Tools
from compat.review_priority import demangle
from compat.weak_review import export


class DemanglerFallbackTests(Environment):
    def tool(self, name, labels):
        path=self.base/name
        path.write_text('#!/usr/bin/python3\nimport sys\nlabels='+repr(labels)+
            '\nif "--version" in sys.argv: print("Synthetic '+name+' 1")\n'
            'else:\n for line in sys.stdin:\n  text=line.rstrip("\\n");print(labels.get(text,text))\n')
        path.chmod(0o755)
        return str(path)

    def decoder(self):
        primary=self.tool('llvm-cxxfilt',{'_Zfirst':'sample::first()'})
        fallback=self.tool('c++filt',{'_Zsecond':'sample::second()'})
        config=copy.deepcopy(self.config)
        config['tools'].update(demangler=primary,**{'llvm-cxxfilt':primary,'c++filt':fallback})
        return Tools(self.output,config),primary,fallback

    def test_per_name_fallback_and_both_provenance_identities(self):
        tools,primary,fallback=self.decoder()
        decoded,note=demangle({'_Zfirst','_Zsecond'},tools,self.base)
        self.assertEqual(decoded,{'_Zfirst':'sample::first()','_Zsecond':'sample::second()'})
        self.assertIsNone(note)
        self.assertEqual(tools.review_demangler['path'],primary)
        self.assertEqual(tools.review_demangler['fallback']['path'],fallback)
        self.assertEqual(tools.review_demangler['primary_undemangled_names'],1)
        self.assertEqual(tools.review_demangler['undemangled_names'],0)

    def test_residual_names_and_unavailable_fallback_stay_partial(self):
        tools,_,_=self.decoder()
        decoded,note=demangle({'_Zfirst','_Zsecond','_Zunknown'},tools,self.base)
        self.assertEqual(tools.review_demangler['undemangled_names'],1)
        self.assertIn('1 names could not be demangled',note)
        tools.config['tools']['demangler_fallback']=False
        decoded,note=demangle({'_Zfirst','_Zsecond'},tools,self.base)
        self.assertEqual(decoded,{'_Zfirst':'sample::first()'})
        self.assertEqual(tools.review_demangler['undemangled_names'],1)

    def test_review_export_uses_the_same_decoder(self):
        tools,_,_=self.decoder()
        row=dict(review_id='review',group_review_id='group',symbol='_Zsecond',package='',
                 soname='',path='/sample',review_decision='')
        findings=[dict(review=row)]
        export(self.output,findings,tools,write_csv=False)
        self.assertEqual(row['demangled'],'sample::second()')
        self.assertEqual(tools.review_demangler['fallback']['decoded_names'],1)

    def test_failed_fallback_keeps_valid_primary_observations(self):
        tools,_,fallback=self.decoder()
        Path(fallback).write_text('#!/usr/bin/python3\nraise SystemExit(1)\n')
        decoded,note=demangle({'_Zfirst','_Zsecond'},tools,self.base)
        self.assertEqual(decoded,{'_Zfirst':'sample::first()'})
        self.assertEqual(tools.review_demangler['status'],'PARTIAL')
        self.assertEqual(tools.review_demangler['fallback']['status'],'FAILED')
        self.assertIsNotNone(note)
