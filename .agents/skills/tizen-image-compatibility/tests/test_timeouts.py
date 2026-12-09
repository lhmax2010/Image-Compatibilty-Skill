"""Whole CLI tests have load headroom; production timeouts remain independent."""
import os,unittest
from unittest.mock import patch


class TimeoutTests(unittest.TestCase):
    def test_scale_applies_to_cli_minimum_and_regular_subprocess_budget(self):
        from test_support import subprocess_timeout
        with patch.dict(os.environ,{'COMPAT_TEST_TIMEOUT_SCALE':'2'}):
            self.assertEqual(subprocess_timeout(30),60)
            self.assertEqual(subprocess_timeout(30,cli=True),360)
        with patch.dict(os.environ,{'COMPAT_TEST_TIMEOUT_SCALE':'1'}):
            self.assertEqual(subprocess_timeout(30,cli=True),180)
            self.assertEqual(subprocess_timeout(240,cli=True),240)

    def test_invalid_scale_refuses_before_starting_a_subprocess(self):
        from test_support import subprocess_timeout
        for value in ('0','-1','NaN','inf','invalid'):
            with self.subTest(value=value),patch.dict(os.environ,{'COMPAT_TEST_TIMEOUT_SCALE':value}):
                with self.assertRaises(ValueError):subprocess_timeout(30)
