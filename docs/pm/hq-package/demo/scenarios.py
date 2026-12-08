"""Exercise the installed CLI on synthetic inputs. Compiled fixture bytes are read only."""
import csv
import html
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

SKILL = Path(__file__).resolve().parents[1]/'tizen-image-compatibility'
ENGINE = [sys.executable, str(SKILL/'scripts/tizen_compat.py')]
WORKFLOW = [sys.executable, str(SKILL/'scripts/compat_workflow.py')]


def require(condition, message):
    if not condition:
        raise ValueError('Expected '+message)


def read(path):
    return json.loads(path.read_text())


def run(argv, codes=(0,)):
    reply = subprocess.run([str(x) for x in argv], capture_output=True, text=True, timeout=300)
    if reply.returncode not in codes:
        raise RuntimeError(f'{Path(str(argv[0])).name} exited {reply.returncode}\n{reply.stdout}\n{reply.stderr}')
    return reply.stdout


def report(out, args, codes):
    run([*ENGINE,*args,'--mode','static','--output',out],codes)
    data = read(out/'run-summary.json')
    require(data.get('report_status')=='COMPLETE','completed report')
    return data


def check_markdown(out):
    reports = sorted(out.rglob('*.md'))
    expected = [out/name/'summary.md' for name in ('static','resources','requirements','modules-report')]
    require(all(p in reports for p in expected) and any((out/'batch') in p.parents for p in reports),
            'all required demo Markdown surfaces')
    residue = re.compile(r"""&quot;|&#x27;|&amp;quot;|\{\s*["'][^"'\n]*["']\s*:""")
    for path in reports:
        if match := residue.search(path.read_text()):
            raise ValueError(f'T-MARKDOWN-CLEAN: {path.relative_to(out)} contains {match[0]!r}')
    print(f'PASS T-MARKDOWN-CLEAN ({len(reports)} Markdown files)', flush=True)


def sources(base):
    roots = [base/s for s in ('baseline','candidate')]
    for root in roots:
        (root/'usr/lib').mkdir(parents=True)
    return roots


def pair(roots):
    return ['--baseline',roots[0],'--candidate',roots[1]]


def compile_file(source, output, *flags, compiler='gcc'):
    run([compiler,*flags[:1],source,*flags[1:],'-o',output])


def csv_rows(file):
    with file.open(newline='') as stream:
        return list(csv.DictReader(stream))


def demo(out):
    passed = []
    def check(number, label, **measured):
        passed.append({'scenario':number,'observation':label,'measured':measured})
        print(f'PASS {number}. {label}',json.dumps(measured,sort_keys=True),flush=True)

    doctor = json.loads(run([*WORKFLOW,'doctor']))
    require(doctor['offline'] and doctor['tools']['readelf'],'offline doctor with readelf')
    check(1,'Offline collector available',readelf=True)
    fixture = out/'fixture'
    run([sys.executable,SKILL/'scripts/make_synthetic_fixture.py',fixture])
    original = [fixture/'baseline',fixture/'candidate']
    static = report(out/'static',pair(original),(1,))
    require(static['finding_counts']['INCOMPATIBLE']>0,'confirmed synthetic regression')
    check(2,'Static comparison detects deliberate changes',incompatible=static['finding_counts']['INCOMPATIBLE'])

    job = out/'job.json'
    job.write_text(json.dumps(dict(baseline='fixture/baseline',candidate='fixture/candidate',
                                   output='workflow',objective='STATIC_REPORT',mode='static')))
    plan = json.loads(run([*WORKFLOW,'plan','--config',job]))
    require(plan['status']=='READY_TO_ATTEMPT','ready workflow input')
    run([*WORKFLOW,'run','--config',job],(1,))
    summary = json.loads(run([*WORKFLOW,'summary','--output',out/'workflow']))
    require(summary['objective_completion']=='COMPLETE' and summary['report_status']=='COMPLETE','complete requested static work with partial broad coverage')
    check(3,'Workflow writes a complete report with partial coverage',exit_code=1,coverage='PARTIAL')

    roots = sources(out/'review')
    cpp = out/'fixture.cpp'
    cpp.write_text("""
#ifdef CANDIDATE
#define VIS __attribute__((visibility("hidden")))
#else
#define VIS
int removed(int x) { return x*2; }
#endif
template <class T> VIS T twice(T x) { return x+x; }
struct VIS Shape { virtual ~Shape() {} virtual int sides() { return 0; } };
int retained(int x) { Shape s; return twice(x)+twice(long(x))+s.sides(); }
""")
    for n,root in enumerate(roots):
        compile_file(cpp,root/'usr/lib/fixture.so','-O0','-shared','-fPIC','-Wl,-soname,fixture.so',
                     *(['-DCANDIDATE'] if n else []),compiler='g++')
    pending = out/'pending'
    before = report(pending,pair(roots),(1,))
    rows = csv_rows(pending/'weak-export-review.csv')
    require(rows and before['review']['pending']>0,'pending weak copies')
    decisions = out/'decisions.csv'
    with decisions.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]))
        writer.writeheader()
        for row in rows:
            writer.writerow(row | dict(review_decision='ACCEPT',reviewer='fixture',review_note='synthetic decision'))
    after = report(out/'reviewed',['--reuse',pending,'--review-decisions',decisions],(1,))
    require(after['review']['accepted']==before['review']['pending'] and after['review']['pending']==0
            and after['finding_counts']['INCOMPATIBLE']>0,'accepted review and surviving incompatible removal')
    check(4,'Owner decisions clear weak copies and preserve the confirmed removal',accepted=after['review']['accepted'])

    roots = sources(out/'policy')
    c = out/'policy.c'
    c.write_text('#ifndef CANDIDATE\nint callback(void){return 1;}\n#endif\nint main(void){return 0;}\n')
    for n,root in enumerate(roots):
        prod = root/'usr/bin/fixture'
        prod.parent.mkdir()
        compile_file(c,prod,'-rdynamic',*(['-DCANDIDATE'] if n else []))
        tests = root/'testcase/fixture-ut'
        tests.parent.mkdir()
        shutil.copyfile(prod,tests)
    sr = report(out/'policy-report',pair(roots),(0,1))
    reasons = csv_rows(out/'policy-report/findings.csv')
    require(any(r['interface']=='callback' and r['reason_code']=='TEST_BINARY_SCOPE' for r in reasons)
            and sr['review']['by_kind']['EXECUTABLE_EXPORT']['pending']>0,'separate test and executable review scopes')
    check(5,'Test changes are separated from executable owner review',test_objects=sr['test_scope']['objects'])

    roots = sources(out/'growth')
    c=out/'growth.c'
    c.write_text('static const unsigned char data[LENGTH]={1}; const void *sample(void){return data;}\n')
    for n,root in enumerate(roots):
        compile_file(c,root/'usr/lib/size.so','-shared','-fPIC','-nostdlib','-DLENGTH='+str(16 if not n else 65536))
    sr = report(out/'resources',pair(roots),(0,1))
    size = sr['resource']['totals']['runtime']['file_bytes']
    md = (out/'resources/summary.md').read_text()
    ranking = md.split('### Top objects growth by bytes',1)[-1].split('###',1)[0]
    require(size['delta']>0 and '### Totals' in md and '### Top objects growth by bytes' in md
            and 'size.so' in ranking,'positive paired delta and the growing object in Top-N')
    print('Totals (bytes)   baseline   candidate   paired delta')
    print('Runtime ELF    ',size['baseline'],size['candidate'],size['delta'])
    print('Top objects by byte growth:',ranking.strip())
    check(6,'Measured ELF growth appears in totals and Top-N',paired_bytes=size['delta'])

    roots = sources(out/'available')
    providers = out/'providers'
    providers.mkdir()
    c = out/'provider.c'
    c.write_text('int example_value(void){return 1;}\n')
    for tag in ('provided','missing'):
        compile_file(c,providers/(tag+'.so'),'-shared','-fPIC','-nostdlib','-Wl,-soname,'+tag+'.so')
    c = out/'consumer.c'
    c.write_text('int marker(void){return 0;}\n')
    for n,root in enumerate(roots):
        lib = root/'usr/lib'
        shutil.copyfile(providers/'provided.so',lib/'provided.so')
        if not n:
            shutil.copyfile(providers/'missing.so',lib/'missing.so')
        compile_file(c,lib/'consumer.so','-shared','-fPIC','-nostdlib','-Wl,--no-as-needed',
                     providers/'provided.so',providers/'missing.so')
    sr = report(out/'requirements',pair(roots),(1,))
    verdict = sr['verdicts']['candidate_self_consistency']
    require(verdict['scope']=='IMAGE_AVAILABLE_SET' and verdict['failed']==1 and verdict['satisfied']==1,
            'exactly one satisfied and one failed candidate requirement')
    check(7,'Available set proves one present and one missing dependency',satisfied=1,failed=1)

    roots = sources(out/'modules')
    c=out/'module.c'
    c.write_text('const char info[] __attribute__((section(".modinfo")))="vermagic=fixture";\n'
                 'struct record { unsigned long crc; char name[64-sizeof(unsigned long)]; };\n'
                 'const struct record entry __attribute__((section("__versions")))={CRC,"fixture_import"};\n')
    for n,root in enumerate(roots):
        compile_file(c,root/'usr/lib/fixture.ko','-c','-DCRC='+str(n+1))
    sr = report(out/'modules-report',pair(roots),(0,1))
    km=sr['kernel_modules']
    require(km['vermagic_equal']==1 and km['modules_crc_changed']==1 and km['total_changed_crcs']==1,
            'equal version magic and one changed import CRC')
    check(8,'Paired module retains vermagic and changes an import CRC',equal_vermagic=1,changed_crcs=1)

    for side,root in zip(('old','new'),original):
        folder=out/side
        folder.mkdir()
        with tarfile.open(folder/'pair.tar','w') as tar:
            tar.add(root/'etc',arcname='etc')
        if side=='old':
            shutil.copyfile(folder/'pair.tar',folder/'solo.tar')
    plan_dir,batch=out/'plan',out/'batch'
    run([*WORKFLOW,'plan','--baseline',out/'old','--candidate',out/'new','--output',plan_dir,'--work',batch])
    states=sorted(p['status'] for p in read(plan_dir/'plan.json')['pairs'])
    require(states==['BLOCKED','READY'],'one ready and one blocked pair')
    cmd=[*WORKFLOW,'batch','--plan',plan_dir/'plan.json','--output',batch]
    run(cmd,(3,))
    fresh=read(batch/'batch-summary.json')
    run(cmd,(3,))
    repeat=read(batch/'batch-summary.json')
    require((batch/'batch-index.html').is_file() and fresh['totals']['stage_actions']=={'COMPLETED':7}
            and repeat['totals']['stage_actions']=={'SKIPPED':7} and repeat['totals']['reports']==1
            and len(repeat['blocked_pairs'])==1,'one report, blocked pair and seven verified skips')
    check(9,'Batch indexes both pairs and reuses all completed stages',reported=1,blocked=1,skipped=7)
    from structured_scenarios import added
    added(out,SKILL,compile_file=compile_file,report=report,pair=pair,sources=sources,check=check)
    return passed


if __name__=='__main__':
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    facts=demo(out)
    check_markdown(out)
    (out/'demo-summary.json').write_text(json.dumps(facts,indent=2)+'\n')
    if len(sys.argv)>2:
        examples=Path(sys.argv[2])
        # Export real, stable report rows. Full reports contain paths and run-specific evidence.
        for source, name in [('resources/resource-summary.csv','size-totals.csv'),
                             ('resources/resource-objects.csv','size-objects.csv'),
                             ('pending/weak-export-review.csv','owner-review.csv'),
                             ('decisions.csv','owner-decisions.csv')]:
            shutil.copyfile(out/source,examples/name)
        exchange=examples/'hash-exchange';exchange.mkdir(exist_ok=True)
        for name in ('plan-block.txt','results-block.txt','validation-block.txt'):
            shutil.copyfile(out/'exchange-demo'/name,exchange/name)
        (exchange/'README.md').write_text('# Synthetic exchange blocks\n\nThe reproducible demo uses fake identities and fake transport only. Read the [plan](plan-block.txt), [results](results-block.txt) and [ingested counts](validation-block.txt), each with its SHA256. No target runs.\n')
        (examples/'demo-summary.json').write_text(json.dumps(facts,indent=2)+'\n')
        (examples/'index.html').write_text('<!doctype html><meta charset="utf-8"><title>Synthetic examples</title>'
            '<h1>Observed synthetic examples</h1><ol>'+''.join('<li>'+html.escape(f['observation'])+
            '<ul>'+''.join('<li>'+html.escape(k.replace('_',' '))+': '+html.escape(str(v))+'</li>'
            for k,v in f['measured'].items())+'</ul></li>' for f in facts)+'</ol>\n')
        (examples/'README.md').write_text('# Synthetic examples\n\nOpen [the observed results](index.html) or '
            '[the measured counts](demo-summary.json). Inspect [resource totals](size-totals.csv), '
            '[individual objects](size-objects.csv), [the review queue](owner-review.csv) or '
            '[the filled decisions](owner-decisions.csv). Run the included demo for complete reports and evidence.\n')
