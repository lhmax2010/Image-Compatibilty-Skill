"""Build small real ELF RPM fixtures with the VD report's main observation types."""
import os
from pathlib import Path
import shlex
import subprocess
import sys

root = Path(sys.argv[1]).resolve()
if not root.is_relative_to(Path.cwd().resolve()):
    raise SystemExit('Choose a new fixture directory in this workspace')
root.mkdir()
(root/'tmp').mkdir()
os.environ.update({key:str(root/'tmp') for key in ('TMPDIR','TMP','TEMP')})

def run(argv, log):
    with (root/log).open('ab') as stream:
        subprocess.run(argv, stdout=stream, stderr=subprocess.STDOUT, check=True)

def name(group, index):
    namespace = f'compatibility_report_fixture_group_{group:02d}'
    symbol = f'configured_template_contract_with_long_signature_{index:03d}'
    return f'_ZN{len(namespace)}{namespace}{len(symbol)}{symbol}IiEEvT_'

def exports(group, indexes, weak, padding=False):
    lines = ['.text']
    for i in indexes:
        ident = name(group,i)
        lines += [f'.{"weak" if i in weak else "globl"} {ident}',f'.type {ident},@function',f'{ident}:']
        if padding and i in range(91,96):
            lines.append('nop')
        lines += ['ret',f'.size {ident},.-{ident}']
    return '\n'.join(lines)+'\n'

provider = root/'provider.s'
provider.write_text(exports(0,range(50),set()))
run(['gcc','-shared','-nostdlib',str(provider),'-Wl,-soname,libwp5provider.so.1',
     '-o',str(root/'libwp5provider.so.1')],'build-elf.log')
for side in ('base','cand'):
    top=root/side
    top.mkdir()
    install=['mkdir -p "%{buildroot}/usr/lib/wp5"',
             f'cp {shlex.quote(str(root/"libwp5provider.so.1"))} "%{{buildroot}}/usr/lib/wp5/"']
    preamble = []
    files=['%files\n/usr/lib/wp5/libwp5provider.so.1\n']
    for i in range(60):
        group = i%12+1
        asm=root/f'{side}-{i}.s'
        indexes = list(range(100)) if side == 'base' else [n for n in range(100) if n not in range(31)]
        weak = set(range(30)) if side=='base' else set(range(31,76))
        asm.write_text(exports(group,indexes,weak,side=='cand')+'.data\n'+''.join(
            f'.quad {name(0,j)}\n' for j in range(150)))
        library=root/f'{side}-{i}.so'
        run(['gcc','-shared','-nostdlib',str(asm),str(root/'libwp5provider.so.1'),
             f'-Wl,-soname,libwp5test{i}.so.1','-o',str(library)],'build-elf.log')
        pkg=f'wp5-fixture-{i:03d}'
        path=f'/usr/lib/wp5/{pkg}'
        preamble += [f'%package -n {pkg}\nSummary: SPDX fixture object\n%description -n {pkg}\nSynthetic WP-5 fixture\n']
        install += [f'mkdir -p "%{{buildroot}}{path}"',f'cp {shlex.quote(str(library))} "%{{buildroot}}{path}/object.so"']
        files += [f'%files -n {pkg}\n{path}/\n']
    spec=top/'fixture.spec'
    spec.write_text('Name: wp5-fixture-provider\nVersion: 1\nRelease: 1\nSummary: Synthetic WP-5 provider\n'
                    'License: MIT\n%description\nSynthetic fixture\n'+'\n'.join(preamble)+'\n%install\n'
                    +'\n'.join(install)+'\n\n'+'\n'.join(files))
    run(['rpmbuild','-bb','--define',f'_topdir {top}','--define',f'_tmppath {root}/tmp',
         '--define','__os_install_post %{nil}','--define','_binary_payload w3.gzdio',str(spec)],'build-rpm.log')
