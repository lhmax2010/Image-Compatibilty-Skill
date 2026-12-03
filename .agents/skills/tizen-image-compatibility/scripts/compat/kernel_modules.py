"""Offline Linux module metadata from bounded ELF section ranges."""
from .core import finding


def read_metadata(path, sections, word_size, endian):
    fields = {}
    for section in ('.modinfo', '__versions'):
        ranges = [(int(offset,16),int(length,16)) for _,name,kind,_,offset,length,_ in sections
                  if name == section and kind == 'PROGBITS']
        if len(ranges) != 1:
            continue
        offset,length = ranges[0]
        if length > 16 << 20 or offset + length > path.stat().st_size:
            continue
        with path.open('rb') as stream:
            stream.seek(offset)
            raw = stream.read(length)
        if len(raw) != length:
            continue
        if section == '.modinfo':
            for key in ('vermagic','depends'):
                values = [v[len(key)+1:] for v in raw.split(b'\0') if v.startswith(key.encode()+b'=')]
                if len(values) == 1 and values[0].isascii():
                    fields[key] = values[0].decode()
        elif length % 64 == 0 and word_size in (4,8) and endian in ('big','little'):
            imports = {}
            for start in range(0,length,64):
                name,sep,_ = raw[start+word_size:start+64].partition(b'\0')
                if not sep or not name or not name.isascii() or name.decode() in imports:
                    break
                imports[name.decode()] = int.from_bytes(raw[start:start+word_size],endian)
            else:
                fields['import_crc'] = imports
    return fields


def compare_modules(a,b):
    sides = [{o['path']:o for o in m['elf_objects'] if o['path'].endswith('.ko')
              and o.get('type','').split(' ',1)[0]=='REL'} for m in (a,b)]
    old,new = sides
    totals = dict(modules_compared=0, vermagic_equal=0, vermagic_changed=0, modules_crc_changed=0,
                  total_changed_crcs=0, vermagic_unmeasured=0, crc_unmeasured=0)
    observations = []
    for path in sorted(old.keys() | new.keys()):
        if path not in old or path not in new:
            observations.append(finding('kernel',path,'module path observed',path in old,path in new,
                                        'UNKNOWN','INFO',reason_code='MODULE_PATH_CHANGED'))
            continue
        totals['modules_compared'] += 1
        left,right = (side[path].get('module_metadata',{}) for side in sides)
        reasons = []
        facts = {}
        if not left.get('vermagic') or not right.get('vermagic'):
            totals['vermagic_unmeasured'] += 1
        elif left['vermagic'] != right['vermagic']:
            totals['vermagic_changed'] += 1
            reasons.append('MODULE_VERMAGIC_CHANGED')
        else:
            totals['vermagic_equal'] += 1
        if 'import_crc' not in left or 'import_crc' not in right:
            totals['crc_unmeasured'] += 1
        else:
            x,y = left['import_crc'],right['import_crc']
            facts = dict(changed=sum(x[k]!=y[k] for k in x.keys() & y.keys()),
                         added=len(y.keys()-x.keys()),removed=len(x.keys()-y.keys()))
            if any(facts.values()):
                reasons.append('MODULE_IMPORT_CRC_CHANGED')
                totals['modules_crc_changed'] += 1
                totals['total_changed_crcs'] += facts['changed']
        if reasons:
            observations.append(finding('kernel',path,'kernel module build pairing',left.get('vermagic'),
                {'vermagic':right.get('vermagic'),**facts},'UNKNOWN','HIGH','offline module section comparison',
                old[path].get('evidence',[])+new[path].get('evidence',[]),
                action='Ship the kernel and modules from the same build. Module versioning rejects mismatched import CRCs.',
                reason_code=reasons[-1]) | {'module_reason_codes':reasons})
    return totals,observations
