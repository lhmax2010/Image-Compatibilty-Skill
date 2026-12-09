"""Shared test-only subprocess deadlines, independent of product resource gates."""
import math,os


def subprocess_timeout(base,*,cli=False):
    scale=float(os.environ.get('COMPAT_TEST_TIMEOUT_SCALE','1'))
    if not math.isfinite(scale) or scale<=0:raise ValueError('COMPAT_TEST_TIMEOUT_SCALE must be positive and finite')
    seconds=max(180,base) if cli else base
    result=seconds*scale
    if not math.isfinite(result) or result<=0:raise ValueError('Invalid test timeout')
    return result
