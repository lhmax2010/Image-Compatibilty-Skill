"""Explain new-layer risks using measured candidate protection and identity."""
from collections import Counter

ELIGIBLE=('.got','.data.rel.ro','.init_array','.fini_array','.dynamic')


def relro_classification(left,right,old=None,new=None):
    result={'subreason':'EVIDENCE_INCOMPLETE'}
    if old and new and (old.get('soname')!=new.get('soname') or any(
            old.get(k) and new.get(k) and old[k]!=new[k] for k in ('machine','class'))):
        return {'subreason':'OBJECT_PAIR_IDENTITY_UNPROVEN'}
    if any(d.get('status')!='COMPLETE' for d in (left,right)):return result
    sections=right.get('sections')
    if not sections or not right.get('header'):return result
    loads=[p for p in right['program_headers'] if p['type']=='LOAD' and p['flags']&2]
    relro=[p for p in right['program_headers'] if p['type']=='GNU_RELRO']
    def contains(p,s):return p['vaddr']<=s['addr'] and s['addr']+s['size']<=p['vaddr']+p['memsz']
    eligible=[s for s in sections if s.get('size',0)>0 and s.get('flags',0)&2 and s.get('flags',0)&1
              and any(s.get('name')==n or s.get('name','').startswith(n+'.') for n in ELIGIBLE)]
    if any(not any(contains(p,s) for p in loads) for s in eligible):return result
    unprotected=[s for s in eligible if not any(contains(p,s) for p in relro)]
    result.update(eligible_sections=len(eligible),unprotected_sections=len(unprotected),
                  eligible_bytes=sum(s['size'] for s in eligible),unprotected_bytes=sum(s['size'] for s in unprotected))
    result['subreason']=('NO_RELRO_ELIGIBLE_CONTENT' if not eligible else
        'RELRO_ELIGIBLE_CONTENT_UNPROTECTED' if unprotected else 'RELRO_MERGED_OR_RESIZED')
    return result


def flag_directions(before,after):
    return {**{key+'_REMOVED':1 for key in sorted(set(before)-set(after))},
            **{key+'_ADDED':1 for key in sorted(set(after)-set(before))}}


def tls_models(names):
    models=set()
    for name in names:
        if any(t in name for t in ('TLS_GD','TLSGD','DTPMOD','DTPOFF')):models.add('GD')
        elif any(t in name for t in ('TLS_LDM','TLS_LD','TLSLD')):models.add('LD')
        elif any(t in name for t in ('TLS_IE','GOTTPOFF','TLS_TPREL','TLSIE')):models.add('IE')
        elif any(t in name for t in ('TLS_LE','TPOFF','TLSLE')):models.add('LE')
        elif 'TLSDESC' in name:models.add('DESC')
        else:models.add('OTHER')
    return sorted(models)


def removed_replacement(row,a,b):
    path=row.get('component');obj=next((o for o in a.get('elf_objects',[]) if o.get('path')==path),None)
    if not obj or not obj.get('soname'):return None
    matches=[o for o in b.get('elf_objects',[]) if o.get('soname')==obj['soname'] and
             all(obj.get(k) and obj[k]==o.get(k) for k in ('machine','class'))]
    if not matches:return None
    return {'subreason':'MOVED_OR_RENAMED','replacement_count':len(matches),
            'replacement_identities':[{'path':o['path'],'sha256':o.get('sha256')} for o in matches[:20]],
            'scope':'Observed same-ABI SONAME replacement; no API or runtime compatibility is asserted.'}


def summarize(rows):
    sub=Counter();flags=Counter();tls=Counter()
    for row in rows:
        detail=row.get('risk_details',{})
        if detail.get('subreason'):sub[detail['subreason']]+=1
        flags.update(detail.get('flag_directions',{}))
        if detail.get('tls_direction'):tls[detail['tls_direction']]+=1
    return {'by_subreason':dict(sub),'flag_directions':dict(flags),'tls_directions':dict(tls)}
