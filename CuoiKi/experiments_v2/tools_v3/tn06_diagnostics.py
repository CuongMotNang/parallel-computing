"""Post-confirmation diagnostics, with no changes to kernel or completed runs."""
from pathlib import Path
import sys,subprocess,csv,re,json
from statistics import median
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import v3
from storage import read_json,write_json,digest,write_csv

case=ROOT/'tn06_reviews'/sys.argv[1]
decision=read_json(case/'decision.json')
root,m=v3.existing(decision['run_id'])
v3.verify(root,m)
args=['gcc',*v3.FLAGS.split(),'-Wall','-Wextra',str(case/'timer_probe.c'),'-o',str(case/'timer_probe')]
compiled=subprocess.run(args,text=True,capture_output=True,check=True)
(case/'timer-build.log').write_text(' '.join(args)+'\n'+compiled.stdout+compiled.stderr)
write_json(case/'timer-provenance.json',dict(source_sha256=digest(case/'timer_probe.c'),binary_sha256=digest(case/'timer_probe'),
           gcc=v3.command(['gcc','-dumpfullversion']).stdout.strip(),flags=v3.FLAGS,kind='diagnostic; never pooled with kernel reps'))
timer=[]
with (v3.RUNS/'.lock').open('a') as lock:
    v3.fcntl.flock(lock,v3.fcntl.LOCK_EX|v3.fcntl.LOCK_NB)
    for p in (4,16):
        env=v3.openmp_env(p,'spread','threads');env['OMP_WAIT_POLICY']='PASSIVE'
        result=subprocess.run([str(case/'timer_probe'),str(p)],env=env,text=True,capture_output=True,check=True,timeout=60)
        (case/f'timer-p{p}.csv').write_text(result.stdout)
        (case/f'timer-p{p}.log').write_text(result.stderr)
        rows=list(csv.DictReader(result.stdout.splitlines()))
        xs=[float(r['wall_s'])/int(r['calls']) for r in rows]
        cpus=[float(r['thread_cpu_s'])/int(r['calls']) for r in rows]
        timer.append(dict(p=p,median_wall_ns_per_call=median(xs)*1e9,min_wall_ns_per_call=min(xs)*1e9,
                          max_wall_ns_per_call=max(xs)*1e9,median_thread_cpu_ns_per_call=median(cpus)*1e9,
                          cpu_endpoint_changes=sum(r['cpu_first']!=r['cpu_last'] for r in rows),
                          added_calls_per_thread_at_n20=5*((2**20+32768*p-1)//(32768*p))+2,
                          approximate_local_timer_ns=(5*((2**20+32768*p-1)//(32768*p))+2)*median(xs)*1e9))
write_json(case/'timer-summary.json',timer)
pmu=subprocess.run([str(root/'bin/pmu_probe')],text=True,capture_output=True,timeout=30)
(case/'pmu-probe.log').write_text(pmu.stdout+pmu.stderr)
write_json(case/'pmu-availability.json',dict(returncode=pmu.returncode,
           perf_event_paranoid=Path('/proc/sys/kernel/perf_event_paranoid').read_text().strip(),
           perf_binary=v3.shutil.which('perf')))
# Save full disassembly and exact function bodies, then summarize code-generation differences.
dis=subprocess.run(['objdump','-d','--no-show-raw-insn',str(root/'bin/bench')],text=True,capture_output=True,check=True).stdout
(case/'binary-disassembly.txt').write_text(dis)
sections={}
for match in re.finditer(r'^([0-9a-f]+) <([^>]+)>:\n(.*?)(?=\n[0-9a-f]+ <|\Z)',dis,re.M|re.S):
    name=match[2]
    if name in ('tiled_v5._omp_fn.0','scan_profile._omp_fn.0'):
        body=match[3];sections[name]=dict(instructions=len(re.findall(r'^\s*[0-9a-f]+:',body,re.M)),
             timer_call_sites=len(re.findall(r'call.*<omp_get_wtime@plt>',body)),
             barrier_call_sites=len(re.findall(r'call.*<GOMP_barrier@plt>',body)),
             vector_instructions=len(re.findall(r'\bv(?:p|mov|add|mul|xor|broadcast|extract|insert)\w*',body)),
             stack_references=len(re.findall(r'\(%rsp\)|\(%rbp\)',body)))
        (case/(name+'.asm')).write_text(body)
write_json(case/'assembly-summary.json',dict(binary_sha256=digest(root/'bin/bench'),functions=sections,
           same_algorithm_macros=True,only_profile_macro_differs=True,
           note='Instruction/call-site counts describe this GCC build; do not identify causality or dynamic cost.'))
oldroot,oldm=v3.existing('20261209T020637Z-v3-profiling-11c5fc35')
write_json(case/'binary-equivalence.json',dict(previous=read_json(oldroot/'build.json')['binary_sha256'],
           confirmation=read_json(root/'build.json')['binary_sha256'],
           binaries_equal=read_json(oldroot/'build.json')['binary_sha256']==read_json(root/'build.json')['binary_sha256']))
telemetry=[]
for label,run in [('previous',oldroot),('confirmation',root)]:
    for session in (run/'sessions').iterdir():
        data=dict(label=label,session=str(session.relative_to(ROOT)))
        p=session/'windows-load.csv'
        if p.exists():
            with p.open(encoding='utf-8-sig',newline='') as f: load=list(csv.DictReader(f))
            busy=[]
            for a,z in zip(load,load[1:]):
                idle=int(z['idle_100ns'])-int(a['idle_100ns'])
                total=int(z['kernel_100ns'])-int(a['kernel_100ns'])+int(z['user_100ns'])-int(a['user_100ns'])
                if total>0:busy.append(1-idle/total)
            if busy:data.update(host_cpu_min=min(busy),host_cpu_median=median(busy),host_cpu_max=max(busy))
        for name in ('before','after'):
            p=session/(name+'.json')
            if p.exists():
                val=read_json(p);data[name]=dict(loadavg=val.get('loadavg'),cgroups=val.get('cgroups'),telemetry_candidates=val.get('telemetry_candidates_milli'))
        p=session/'telemetry-overhead.json'
        if p.exists():data['sampler_overhead']=read_json(p)
        telemetry.append(data)
write_json(case/'telemetry-comparison.json',telemetry)
# Per-rep phase sums are diagnostic thread wall-time only; no percentages or causal correction.
ph=[]
for (mid,b),r in v3.accepted(root,m).items():
    c=m['measures'][mid]
    if c['kind']!='profile':continue
    for rep in range(10):
        ps=[x for x in r['data']['phases'] if x[0]==rep]
        wall=r['data']['times'][rep][1]
        ph.append(dict(p=c['threads'],block=b,rep=rep,kernel_wall_s=wall,
                       sum_reduce_thread_wall_s=sum(x[2] for x in ps),sum_offset_thread_wall_s=sum(x[3] for x in ps),
                       sum_scan_thread_wall_s=sum(x[4] for x in ps),sum_barrier_thread_wall_s=sum(x[5] for x in ps),
                       max_thread_elapsed_s=max(x[6] for x in ps),sum_thread_elapsed_s=sum(x[6] for x in ps)))
write_csv(case/'phase-diagnostics.csv',ph[0].keys(),ph)
print(json.dumps(dict(timer=timer,assembly=sections,binaries_equal=read_json(case/'binary-equivalence.json')['binaries_equal'])))
