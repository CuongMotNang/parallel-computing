"""One predeclared TN06 confirmation; preserves Combined and sealed V3 sources."""
from pathlib import Path
import sys, subprocess, json, re, shutil
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import v3
from storage import read_json, write_json, write_csv, digest

COMBINED='20261209T021743Z-v3-combined-c26893a2'
OLD='20261209T020637Z-v3-profiling-11c5fc35'

def inventory(folder):
    return {str(p.relative_to(folder)):digest(p) for p in sorted(folder.rglob('*')) if p.is_file()}

def analyze(root,m):
    found=v3.verify(root,m)
    ts=v3.tables(root,m,found)
    st={(r['measure_id'],r['block_id']):r for r in ts['statistics']}
    outcomes=[]
    for p in (4,16):
        a=next(k for k,c in m['measures'].items() if c['threads']==p and c['algo']=='v5')
        z=next(k for k,c in m['measures'].items() if c['threads']==p and c['kind']=='profile')
        hs=[st[z,b]['median_s']/st[a,b]['median_s']-1 for b in (1,2)]
        gaps={name:next(r['gap'] for r in ts['pairs'] if r['measure_id']==mid) for name,mid in [('v5',a),('instrumented',z)]}
        cvs={f'{name}_block{b}':st[mid,b]['cv'] for name,mid in [('v5',a),('instrumented',z)] for b in (1,2)}
        checks=dict(gap_le_25=all(x<=.25 for x in gaps.values()),cv_le_20=all(x<=.20 for x in cvs.values()),
                    overhead_nonnegative=min(hs)>=0,overhead_difference_le_10pp=abs(hs[1]-hs[0])<=.10)
        outcomes.append(dict(p=p,H=hs,gaps=gaps,cvs=cvs,checks=checks,passed=all(checks.values())))
    return outcomes,ts

def main():
    case=ROOT/'tn06_reviews'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    case.mkdir(parents=True)
    print('Evidence '+str(case),flush=True)
    croot,cm=v3.existing(COMBINED)
    before=inventory(croot)
    write_json(case/'combined-before-sha256.json',before)
    write_json(case/'source-before.json',v3.legacy.hashes())
    protected=[ROOT/'docs'/n for n in (v3.PLAN,v3.CSV,'UNCERTAINTY_ANALYSIS_PLAN.md','V3_GO_NO_GO.md','V3_PROFILING_OVERHEAD.md')]+[v3.SEAL]
    write_json(case/'protected-docs-before.json',{str(p.relative_to(ROOT)):digest(p) for p in protected})
    v3.verify(croot,cm)
    for p in protected:
        target=case/'protocol'/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    plan=dict(approved_request='Continue TN06 after completed Combined; no threshold changes or Combined rerun',
              version=3,confirmation_attempts=1,baseline='v5',instrumented='blocked_opt_profile',n=2**20,p=[4,16],B=32768,
              data_seed=2026,blocks=2,reps=10,warmups=2,block1='p4 A-B; p16 A-B',block2='p4 B-A; p16 B-A',
              policy=dict(wait='PASSIVE',bind='spread',places='threads'),
              gates=dict(gap_max=.25,cv_per_block_max=.20,H_min=0,H_block_difference_max=.10),
              diagnostic_plan=['static source/assembly comparison','one timer microbenchmark suite p=4/16; 3 batches x 100000 calls per thread; no kernel data selection'],
              stop_rule='If confirmation fails: NO-GO, no 15 TN06. If local pass: scope-specific paired validation required before admitting untested TN06 coordinates.',
              no_retry_for_quality=True,no_combined_changes=True,no_final_report_changes=True)
    write_json(case/'confirmation-plan.json',plan)
    write_json(case/'plan-seal.json',{'sha256':digest(case/'confirmation-plan.json')})
    # The existing runner owns the campaign lock, fresh build, suites, guard and telemetry.
    args=[sys.executable,str(ROOT/'scripts/v3.py'),'run','profiling','--execute']
    text=[]
    with (case/'confirmation-console.log').open('x') as log:
        proc=subprocess.Popen(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,bufsize=1)
        for line in proc.stdout:
            log.write(line);log.flush();text.append(line);print(line,end='',flush=True)
        rc=proc.wait()
    match=re.search(r'Run ID (\S+)', ''.join(text))
    if rc or not match: raise RuntimeError('Confirmation failed technically; see console log')
    rid=match[1]; root,m=v3.existing(rid)
    outcomes,ts=analyze(root,m)
    oldroot,oldm=v3.existing(OLD)
    oldout,_=analyze(oldroot,oldm)
    write_json(case/'confirmation-results.json',dict(run_id=rid,outcomes=outcomes,old_outcomes=oldout))
    rows=[]
    for s in ts['statistics']:
        rows.append(s)
    write_csv(case/'confirmation-statistics.csv',rows[0].keys(),rows)
    passed=all(o['passed'] for o in outcomes)
    write_json(case/'decision.json',dict(local_confirmation_passed=passed,tn06_15_accepted=False,
               decision='SCOPE_VALIDATION_REQUIRED' if passed else 'NO-GO',
               thresholds_unchanged=True,combined_used_as_baseline=False,combined_rerun=False,
               run_id=rid,outcomes=outcomes))
    after=inventory(croot)
    assert before==after,'Combined changed'
    assert read_json(case/'source-before.json')==v3.legacy.hashes(),'Sealed source changed'
    assert read_json(case/'protected-docs-before.json')=={str(p.relative_to(ROOT)):digest(p) for p in protected}
    write_json(case/'preservation.json',dict(combined_sha256_unchanged=True,combined_files=len(before),
               source_unchanged=True,protocol_gate_docs_unchanged=True,final_report_untouched=True))
    print('Decision '+('SCOPE_VALIDATION_REQUIRED' if passed else 'NO-GO'),flush=True)
    print('Evidence '+str(case),flush=True)

if __name__=='__main__': main()
