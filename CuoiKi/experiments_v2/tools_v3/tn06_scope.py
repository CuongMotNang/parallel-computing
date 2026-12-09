"""Conditional full-coordinate validation and separate TN06 collection. Never alters V3 gates."""
from pathlib import Path
import sys,random,shutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import v3
from storage import read_json,write_json,digest
from tn06_followup import analyze,inventory,COMBINED

case=ROOT/'tn06_reviews'/sys.argv[1]
local=read_json(case/'decision.json')
if not local['local_confirmation_passed']: raise SystemExit('NO-GO local calibration; scope validation forbidden')
configs=[]
for n in (2**20,2**23,2**26):
    for p in (2,4,8,12,16):
        configs += [v3.Config('TN05','ablation','v5',n,p,bind='spread'),v3.Config('TN06','profile','blocked_opt_profile',n,p,bind='spread')]
plan=dict(purpose='Require per-coordinate evidence before admitting all 15 TN06; no extrapolation from local calibration',
          coordinates=[[n,p] for n in (2**20,2**23,2**26) for p in (2,4,8,12,16)],
          block_seeds=[2026121001,2026121002],within_pair_order=['A-B','B-A'],reps=10,warmups=2,
          gates=dict(Gap_max=.25,CV_max=.20,H_min=0,H_difference_max=.10),attempts_per_coordinate_block=1)
write_json(case/'scope-plan.json',plan)
write_json(case/'scope-plan-seal.json',{'sha256':digest(case/'scope-plan.json')})
with (v3.RUNS/'.lock').open('a') as lock:
    v3.fcntl.flock(lock,v3.fcntl.LOCK_EX|v3.fcntl.LOCK_NB)
    identity,hardware=v3.host()
    root,m=v3.legacy.create('v3-tn06-paired-validation',2026121001,2026,10,False,configs,identity,hardware)
    m.update(schema=3,protocol_version=3,scope='tn06-paired-validation',runtime=v3.runtime(),seal=read_json(v3.SEAL),
             measures={'V3-'+c.id:v3.asdict(c) for c in configs},local_evidence=local['run_id'],
             scope_plan_sha256=digest(case/'scope-plan.json'))
    orders=[]
    for b,seed in enumerate(plan['block_seeds'],1):
        coords=[(n,p) for n in (2**20,2**23,2**26) for p in (2,4,8,12,16)]
        random.Random(seed).shuffle(coords)
        orders.append([mid for n,p in coords for kind in (('ablation','profile') if b==1 else ('profile','ablation'))
                       for mid,c in m['measures'].items() if (c['n'],c['threads'],c['kind'])==(n,p,kind)])
    m['block_schedules']=orders
    (root/'protocol').mkdir()
    for name in (v3.CSV,v3.PLAN):shutil.copyfile(v3.DOCS/name,root/'protocol'/name)
    write_json(root/'manifest.json',m);write_json(root/'manifest-seal.json',{'sha256':digest(root/'manifest.json')})
    print('Scope validation Run ID '+root.name,flush=True)
    v3.build(root,m);v3.correctness(root,root/'bin',False)
    session=root/'sessions'/'paired';session.mkdir(parents=True)
    with v3.sampling(session):
        for b,order in enumerate(orders,1):
            for mid in order:
                r=v3.attempt(root,m,mid,b)
                if r['status']!='accepted':raise RuntimeError('Paired scope technical failure: '+str(r))
                print(f'paired block={b} {mid}: accepted',flush=True)
    found=v3.accepted(root,m)
    v3.export(root,m,found)
    assert len(found)==60
    ts=v3.tables(root,m,found);ss={(s['measure_id'],s['block_id']):s for s in ts['statistics']}
    decisions=[]
    for n,p in [(n,p) for n in (2**20,2**23,2**26) for p in (2,4,8,12,16)]:
        a=next(k for k,c in m['measures'].items() if (c['n'],c['threads'],c['kind'])==(n,p,'ablation'))
        z=next(k for k,c in m['measures'].items() if (c['n'],c['threads'],c['kind'])==(n,p,'profile'))
        hs=[ss[z,b]['median_s']/ss[a,b]['median_s']-1 for b in (1,2)]
        gaps=[next(t['gap'] for t in ts['pairs'] if t['measure_id']==mid) for mid in (a,z)]
        cvs=[ss[mid,b]['cv'] for mid in (a,z) for b in (1,2)]
        passed=max(gaps)<=.25 and max(cvs)<=.20 and min(hs)>=0 and abs(hs[0]-hs[1])<=.10
        decisions.append(dict(n=n,p=p,H=hs,gaps=gaps,cvs=cvs,passed=passed))
    admitted=all(x['passed'] for x in decisions)
    write_json(case/'scope-decision.json',dict(run_id=root.name,all_15_passed=admitted,coordinates=decisions))
    # Integrity check uses source, binary, metadata, schedule, raw and exact exports, without
    # pretending this paired calibration is the V3 global measure schedule.
    assert m['hashes']==v3.legacy.hashes() and m['runtime']==v3.runtime()
    assert digest(root/'manifest.json')==read_json(root/'manifest-seal.json')['sha256']
    assert all(digest(root/'source'/k)==sha for k,sha in m['hashes'].items())
    assert all(digest(root/'bin'/k)==sha for k,sha in read_json(root/'build.json')['binary_sha256'].items())
    write_json(root/'verification.json',dict(passed=True,measure_blocks=60,reps=600,all_15_gate_passed=admitted))
    if admitted:
        v3.gate('combined','20261209T020122Z-v3-large-a0e09c94')
        official,om=v3.create('tn06')
        om.update(tn06_gate=dict(local_run=local['run_id'],scope_run=root.name,
                               decision_sha256=digest(case/'scope-decision.json'),all_15_gate_passed=True))
        write_json(official/'manifest.json',om);write_json(official/'manifest-seal.json',{'sha256':digest(official/'manifest.json')})
        v3.campaign(official,om)
        accepted=v3.verify(official,om)
        assert len(accepted)==30
        write_json(case/'tn06-collection.json',dict(run_id=official.name,verified=True,independent=15,blocks=30,reps=300))
    else:
        print('NO-GO full scope: no official TN06 collection',flush=True)
assert inventory(v3.RUNS/COMBINED)==read_json(case/'combined-before-sha256.json')
