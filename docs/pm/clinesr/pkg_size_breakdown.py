import csv,re,collections,sys
# v2: reads numbers written with a leading apostrophe (CSV guard); prints top growth and top shrink.
f=sys.argv[1]; csv.field_size_limit(1<<30); M=1e6
def n(r,k):
    try: return int(float((r.get(k,'') or '0').lstrip("'")))
    except ValueError: return 0
def cls(p):
    p=p.split(':')[0].lower()
    for c,rx in (('devel',r'-devel\b'),('static',r'-static\b'),('test',r'test'),('debug',r'debug'),('kernel',r'^(kernel|linux)'),('doc/locale',r'-(doc|docs|man|locale|lang)\b'),('python',r'^python')):
        if re.search(rx,p): return c
    return 'other'
S=collections.defaultdict(lambda:[0,0,0]); rows=[]
for r in csv.DictReader(open(f,newline='')):
    c=cls(r['package']); d=n(r,'size_delta'); e=n(r,'file_bytes_delta')
    S[c][0]+=1; S[c][1]+=d; S[c][2]+=e
    rows.append((d,c,e,n(r,'text_delta'),n(r,'symtab_delta'),n(r,'other_delta'),n(r,'eh_delta')))
for c,(k,d,e) in sorted(S.items(),key=lambda x:-x[1][1]):
    print(f'class {c} packages={k} installed_delta_MB={d/M:.1f} elf_file_delta_MB={e/M:.1f} non_elf_delta_MB={(d-e)/M:.1f}')
print('total installed_delta_MB',round(sum(v[1] for v in S.values())/M,1),'elf_file_delta_MB',round(sum(v[2] for v in S.values())/M,1))
rows.sort(reverse=True)
def show(tag,items):
  for i,x in enumerate(items,1):
    print(tag,i,'class',x[1],'installed_MB',round(x[0]/M,1),'elf_MB',round(x[2]/M,1),'text_MB',round(x[3]/M,1),'symtab_MB',round(x[4]/M,1),'other_MB',round(x[5]/M,1),'eh_MB',round(x[6]/M,1))
show('grow',rows[:20]); show('shrink',rows[::-1][:20])
print('packages_grew',sum(1 for x in rows if x[0]>0),'shrank',sum(1 for x in rows if x[0]<0),'same',sum(1 for x in rows if x[0]==0))
