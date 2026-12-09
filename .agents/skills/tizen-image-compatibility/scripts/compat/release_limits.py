"""Explicit version-scoped feature boundaries, independent of compatibility grading."""
from pathlib import Path

FEATURE_SCOPE=(
    'Code generation / disassembly analysis (C12) is not implemented in 1.8.0; planned for 1.9.0.',
    'Relocation-type loader-capability checks are not implemented in 1.8.0; planned for 1.9.0.',
    'Segment/RELRO/section structure comparison is not implemented in 1.8.0; planned for 1.9.0.',
    'Image loader-profile use and device-targeted verification are not implemented in 1.8.0; planned for 1.9.0.')
VDFS_SCOPE=(
    'VD /opt VDFS trusted extraction remains Preview: 11760 security.SMACK64 EPERM restore errors and one system-namespace xattr EINVAL per side.',
    'Version-probe exit 122 is informational. SYSTEM_PRODUCT_DATA is NOT_EXECUTED; the validated VD scope is SYSTEM_ONLY.',
    'Content availability does not prove security-label or ACL restoration.')


def _version():return (Path(__file__).resolve().parents[2]/'VERSION').read_text().strip()


def declarations():
    if not _version().startswith('1.8.'):return []
    return [{'dimension':'execution','component':'*','reason':message} for message in (*FEATURE_SCOPE,*VDFS_SCOPE)]
