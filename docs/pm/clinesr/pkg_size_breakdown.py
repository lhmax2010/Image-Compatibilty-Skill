import csv,re,collections,sys
# v3: reads numbers written with a leading apostrophe; optional image package lists (.packages) to split
# installed-size changes into "in image" and "not in image"; prints top growth and top shrink, no names.
# Usage: pkg_size_breakdown.py resource-packages.csv [image1.packages image2.packages ...]
f=sys.argv[1]; csv.field_size_limit(1<<30); M=1e6
ARCH=r'\.(armv7l|armv7hl|aarch64|noarch|x86_64|i686|i586)$'
def n(r,k):
    try: return int(float((r.get(k,'') or '0').lstrip("'")))
    except ValueError: return 0
def cls(p):
    p=p.split(':')[0].lower()
    for c,rx in (('devel',r'-devel\b'),('static',r'-static\b'),('test',r'test|-ut-|tomato|gcov'),('build-tool',r'^mic-|bootstrap'),
                 ('debug',r'debug'),('kernel',r'^(kernel|linux)'),('doc/locale',r'-(doc|docs|man|locale|lang)\b'),('python',r'^python')):
        if re.search(rx,p): return c
    return 'other'
image=set(); lines=0
for path in sys.argv[2:]:
    for line in open(path,errors='replace'):
        tok=line.split()
        if not tok or tok[0].startswith('#'): continue
        lines+=1; t=tok[0]; a=re.sub(ARCH,'',t)
        image.update({t,a,re.sub(r'-[^-]+-[^-]+$','',a)})
S=collections.defaultdict(lambda:[0,0,0]); I=collections.defaultdict(lambda:[0,0,0]); rows=[]
for r in csv.DictReader(open(f,newline='')):
    name=r['package'].split(':')[0]; c=cls(name); d=n(r,'size_delta'); e=n(r,'file_bytes_delta')
    S[c][0]+=1; S[c][1]+=d; S[c][2]+=e
    if image:
        s='in_image' if name in image else 'not_in_image'
        I[s][0]+=1; I[s][1]+=d; I[s][2]+=e
    rows.append((d,c,e,n(r,'text_delta'),n(r,'symtab_delta'),n(r,'other_delta'),n(r,'eh_delta'),n(r,'load_mem_bytes_delta')))
for c,(k,d,e) in sorted(S.items(),key=lambda x:-x[1][1]):
    print(f'class {c} packages={k} installed_delta_MB={d/M:.1f} elf_file_delta_MB={e/M:.1f} non_elf_delta_MB={(d-e)/M:.1f}')
print('total installed_delta_MB',round(sum(v[1] for v in S.values())/M,1),'elf_file_delta_MB',round(sum(v[2] for v in S.values())/M,1))
if image:
    print('image_list_lines',lines,'image_names',len(image))
    for s,(k,d,e) in sorted(I.items()):
        print(f'scope {s} packages={k} installed_delta_MB={d/M:.1f} elf_file_delta_MB={e/M:.1f}')
rows.sort(reverse=True)
def show(tag,items):
    for i,x in enumerate(items,1):
        print(tag,i,'class',x[1],'installed_MB',round(x[0]/M,1),'elf_MB',round(x[2]/M,1),'text_MB',round(x[3]/M,1),'symtab_MB',round(x[4]/M,1),'other_MB',round(x[5]/M,1),'eh_MB',round(x[6]/M,1),'load_mem_MB',round(x[7]/M,1))
show('grow',rows[:20]); show('shrink',rows[::-1][:20])
print('packages_grew',sum(1 for x in rows if x[0]>0),'shrank',sum(1 for x in rows if x[0]<0),'same',sum(1 for x in rows if x[0]==0))
