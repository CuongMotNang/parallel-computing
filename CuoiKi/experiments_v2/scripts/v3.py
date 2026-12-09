#!/usr/bin/env python3
"""Sealed V3 campaigns. No V1/V2 gate or algorithm is modified."""
import argparse
from collections import Counter
from dataclasses import asdict, replace
import csv
import fcntl
import json
import os
from pathlib import Path
import random
import shutil
from statistics import mean, median, quantiles, stdev
import subprocess
import sys
from time import monotonic
from uuid import uuid4

import run as legacy
from run import ROOT, RUNS, FLAGS, build, command, correctness, host, openmp_env, stamp
from matrix import Config
import locked
from storage import digest, memory, memory_gate, parse_output, validate, read_json, write_json, write_csv
from stability import guest_snapshot
from v3_sampling import sampling

DOCS = ROOT / 'docs'
CSV = 'FINAL_EXPERIMENT_MATRIX_V3.csv'
PLAN = 'EXPERIMENT_PROTOCOL_V3.md'
SEAL = ROOT / 'protocol' / 'v3-lock.json'
SEEDS = [2026121001, 2026121002]
SCOPES = ('required', 'extension-no-tn06', 'tn06', 'combined', 'all', 'smoke', 'large', 'profiling')


def transformed(row):
    c = locked.config(row)
    return replace(c, bind=c.bind if c.tn == 'TN09' else 'spread')


def key(c):
    return (*locked.execution_key(c), 'PASSIVE', 2026, 'int64', 'same-input-predicate', 'run-binary', 'same-block')


def seal():
    if SEAL.exists() or (DOCS / CSV).exists():
        raise ValueError('V3 already sealed; refusing overwrite')
    old = locked.read_matrix(DOCS / locked.CSV_NAME)
    ids = {r['config_id']: 'V3-' + transformed(r).id for r in old}
    rows = []
    for r in old:
        c = transformed(r)
        rows.append({**r, **asdict(c), 'config_id': ids[r['config_id']], 'measure_id': ids[r['measure_id']],
                     'protocol': 3, 'wait_policy': 'PASSIVE', 'blocks': 2,
                     'reps_to_run': 20 if r['action'] == 'measure' else 0,
                     'measure_reps': 20, 'measure_warmups': 4,
                     'warmups_to_run': 4 if r['action'] == 'measure' else 0,
                     'reps_per_block': 10, 'warmups_per_block': 2,
                     'order_seed': SEEDS[0], 'order_seed_block2': SEEDS[1]})
    write_csv(DOCS / CSV, rows[0].keys(), rows)
    write_json(SEAL, {'version': 3, 'matrix_sha256': digest(DOCS / CSV),
                     'protocol_sha256': digest(DOCS / PLAN), 'seeds': SEEDS})
    check_matrix(DOCS / CSV)


def check_matrix(path):
    lock = read_json(SEAL)
    if lock['version'] != 3 or digest(path) != lock['matrix_sha256']:
        raise ValueError('V3 matrix SHA-256 mismatch')
    with path.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    old = locked.read_matrix(DOCS / locked.CSV_NAME)
    expected = {'V3-' + transformed(r).id: r for r in old}
    by = {r['config_id']: r for r in rows}
    if len(rows) != 1438 or len(by) != 1438 or set(by) != set(expected):
        raise ValueError('V3 logical IDs differ')
    owners = []
    for mid, r in by.items():
        prior = expected[mid]
        c = locked.config(r)
        target = by[r['measure_id']]
        if (c != transformed(prior) or r['measure_id'] != 'V3-' + transformed(next(
                x for x in old if x['config_id'] == prior['measure_id'])).id
                or r['action'] != prior['action'] or key(c) != key(locked.config(target))
                or r['request_tier'] != prior['request_tier'] or r['measure_tier'] != prior['measure_tier']):
            raise ValueError('V3 source/alias mismatch: ' + mid)
        constants = {'protocol': 3, 'blocks': 2, 'reps_per_block': 10, 'warmups_per_block': 2,
                     'measure_reps': 20, 'measure_warmups': 4, 'dataset_seed': 2026,
                     'timeout_s': 1200, 'order_seed': SEEDS[0], 'order_seed_block2': SEEDS[1],
                     'affinity_probe': int(c.tn == 'TN09'), 'array_bytes': c.array_bytes,
                     'minimum_available_bytes': c.array_bytes + locked.RESERVE,
                     'reps_to_run': 20 if r['action'] == 'measure' else 0,
                     'warmups_to_run': 4 if r['action'] == 'measure' else 0}
        if r['wait_policy'] != 'PASSIVE' or r['timing_scope'] != c.timing_scope or any(int(r[k]) != v for k,v in constants.items()):
            raise ValueError('V3 constants differ')
        if r['action'] == 'measure':
            owners.append(key(c))
    if len(owners) != 1086 or len(set(owners)) != 1086:
        raise ValueError('V3 independent execution count differs')
    return rows


def selection(scope, rows):
    physical = [r for r in rows if r['action'] == 'measure']
    if scope in ('required', 'extension-no-tn06', 'tn06', 'combined', 'all'):
        def pick(r):
            return {'required': r['measure_tier'] == 'required',
                    'extension-no-tn06': r['measure_tier'] == 'extension' and r['tn'] != 'TN06',
                    'tn06': r['tn'] == 'TN06', 'combined': r['tn'] != 'TN06', 'all': True}[scope]
        return [(r['measure_id'], locked.config(r)) for r in physical if pick(r)]
    if scope == 'smoke':
        cs, _ = locked.selection(locked.read_matrix(DOCS / locked.CSV_NAME), 'smoke')
        return [('V3-' + replace(c, bind=c.bind if c.tn == 'TN09' else 'spread').id,
                 replace(c, bind=c.bind if c.tn == 'TN09' else 'spread')) for c in cs]
    if scope == 'large':
        cs = [Config('TN08', 'scan', a, n, p, bind='spread') for a in
              ('copy', 'blocked', 'blocked_opt', 'blelloch') for n in (2**23, 2**26) for p in (4,12,14,16)]
    else:
        cs = [Config(tn, kind, a, 2**20, p, bind='spread') for p in (4,16) for tn,kind,a in
              [('TN05','ablation','v5'), ('TN06','profile','blocked_opt_profile')]]
    return [('V3-' + c.id, c) for c in cs]


def schedules(items, scope):
    seeds = [2026121011,2026121012] if scope == 'large' else SEEDS
    out = []
    for i, seed in enumerate(seeds):
        order = [mid for mid, _ in items]
        random.Random(seed).shuffle(order)
        if scope == 'profiling':
            order = [mid for p in (4,16) for mid,c in items if c.threads == p]
            if i == 1:
                order = order[0:2][::-1] + order[2:4][::-1]
        out.append(order)
    return seeds, out


def stats(xs):
    q1,_,q3 = quantiles(xs, n=4, method='inclusive')
    return dict(samples=len(xs), median_s=median(xs), mean_s=mean(xs), min_s=min(xs), max_s=max(xs),
                q1_s=q1, q3_s=q3, iqr_s=q3-q1, sd_s=stdev(xs), cv=stdev(xs)/mean(xs),
                cv_over_20=stdev(xs)/mean(xs) > .2,
                near_8ms=sum(abs(x-.008)<=.00015 for x in xs),
                near_16ms=sum(abs(x-.016)<=.00015 for x in xs))


def runtime():
    identity, _ = host()
    t = guest_snapshot()
    script = "$s=[System.Windows.Forms.SystemInformation]::PowerStatus;"
    ps = command(['powershell.exe','-NoProfile','-NonInteractive','-Command',
                  'Add-Type -AssemblyName System.Windows.Forms; ' + script +
                  "[string]$s.PowerLineStatus; powercfg.exe /getactivescheme" ]).stdout.strip()
    cg = {p: {k:v for k,v in vals.items() if k != 'cpu.stat'} for p,vals in t['cgroups'].items()}
    return dict(identity=identity, compiler=command(['gcc','-dumpfullversion']).stdout.strip(),
                cgroups=cg, power_ac_plan=ps, flags=FLAGS)


def create(scope):
    rows = check_matrix(DOCS / CSV)
    env = runtime()
    if env['compiler'] != '15.2.0' or 'i5-12500H' not in env['identity']['cpu_model']:
        raise ValueError('V3 requires GCC 15.2.0 / i5-12500H')
    items = selection(scope, rows)
    if len(env['identity']['allowed_cpus']) < max(c.threads for _,c in items):
        raise ValueError('Insufficient CPU mask')
    identity, hardware = host()
    root, m = legacy.create('v3-' + scope, SEEDS[0], 2026, 10, False, [c for _,c in items], identity, hardware)
    seeds, order = schedules(items, scope)
    m.update(schema=3, scope=scope, protocol_version=3, runtime=env,
             measures={mid: asdict(c) for mid,c in items}, block_seeds=seeds, block_schedules=order,
             effective_policy={'wait':'PASSIVE','bind':'spread','places':'threads'},
             seal=read_json(SEAL), retry_limit=1, extension_append_supported=False)
    (root / 'protocol').mkdir()
    for name in (CSV, PLAN):
        shutil.copyfile(DOCS / name, root / 'protocol' / name)
    write_json(root / 'manifest.json', m)
    write_json(root / 'manifest-seal.json', {'sha256': digest(root / 'manifest.json')})
    print('Run ID ' + root.name, flush=True)
    return root, m


def verify_identity(root, m, live=False):
    if m.get('schema') != 3 or m.get('protocol_version') != 3 or m['run_id'] != root.name:
        raise ValueError('Not a V3 run')
    if digest(root / 'manifest.json') != read_json(root / 'manifest-seal.json')['sha256'] or m['seal'] != read_json(SEAL):
        raise ValueError('V3 manifest/seal changed')
    rows = check_matrix(root / 'protocol' / CSV)
    if digest(root / 'protocol' / PLAN) != m['seal']['protocol_sha256']:
        raise ValueError('Protocol changed')
    items = selection(m['scope'], rows)
    if m['measures'] != {mid:asdict(c) for mid,c in items} or (m['block_seeds'], m['block_schedules']) != schedules(items, m['scope']):
        raise ValueError('Scope or schedule changed')
    for path, sha in m['hashes'].items():
        if digest(root / 'source' / path) != sha:
            raise ValueError('Source snapshot changed: ' + path)
    if (root / 'build.json').exists():
        for path, sha in read_json(root / 'build.json')['binary_sha256'].items():
            if digest(root / 'bin' / path) != sha:
                raise ValueError('Binary changed')
    if live and (runtime() != m['runtime'] or legacy.hashes() != m['hashes']):
        raise ValueError('Live environment/source changed; use a new Run ID')


def accepted(root, m):
    found = {}
    for path in sorted((root / 'attempts').glob('*/*/*/result.json')):
        r = read_json(path)
        mid, b = r['measure_id'], r['block_id']
        if (mid not in m['measures'] or b not in (1,2) or path.parent.name != r['attempt_id']
                or path.parent.parent.name != str(b) or path.parent.parent.parent.name != mid):
            raise ValueError('Attempt provenance differs')
        if r['status'] != 'accepted':
            continue
        if r['run_id'] != root.name or r['environment_id'] != m['seal']['matrix_sha256']:
            raise ValueError('Accepted provenance differs')
        if digest(path.parent / 'stdout.txt') != r['stdout_sha256'] or r['data'] != parse_output((path.parent / 'stdout.txt').read_text()):
            raise ValueError('Raw output changed')
        validate(r['data'], Config(**m['measures'][mid]), 10)
        if memory_gate(Config(**m['measures'][mid]),r['memory_before'],m['compiler']):
            raise ValueError('Accepted attempt violated memory guard')
        if r['memory_before']['swap_pages'] != r['memory_after']['swap_pages'] or r['data']['usage']['major_faults_timed']:
            raise ValueError('Accepted paging')
        if (mid,b) in found:
            raise ValueError('Multiple accepted attempts')
        found[mid,b] = r
    return found


def attempt(root, m, mid, b):
    c = Config(**m['measures'][mid])
    aid = stamp().replace(':','') + '-' + uuid4().hex[:8]
    folder = root / 'attempts' / mid / str(b) / aid
    folder.mkdir(parents=True)
    env = openmp_env(c.threads, c.bind, c.places)
    env['OMP_WAIT_POLICY'] = 'PASSIVE'
    before = memory()
    r = dict(run_id=root.name, environment_id=m['seal']['matrix_sha256'], measure_id=mid,
             block_id=b, attempt_id=aid, started_utc=stamp(), status='interrupted',
             memory_before=before, effective_env={k:v for k,v in env.items() if k.startswith(('OMP_','GOMP_'))})
    write_json(folder / 'started.json', r)
    start = monotonic()
    try:
        reason = memory_gate(c, before, m['compiler'])
        if reason:
            r.update(status='deferred', reason=reason)
            return r
        args = [str(root/'bin'/'bench'), c.kind, c.algo, str(c.n), str(c.threads), str(c.block), '10','2026',str(max(0,c.retention)),str(int(c.tn=='TN09'))]
        with (folder/'stdout.txt').open('w') as out, (folder/'stderr.txt').open('w') as err:
            process = subprocess.Popen(args, stdout=out, stderr=err, env=env, start_new_session=True)
            try:
                rc = process.wait(timeout=1200)
            except BaseException:
                import signal
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                raise
        r.update(returncode=rc, memory_after=memory())
        r['data'] = parse_output((folder/'stdout.txt').read_text())
        r['stdout_sha256'] = digest(folder/'stdout.txt')
        if rc:
            raise ValueError('Benchmark exit ' + str(rc))
        validate(r['data'], c, 10)
        if before['swap_pages'] != r['memory_after']['swap_pages'] or r['data']['usage']['major_faults_timed']:
            r.update(status='retryable', reason='paging')
        else:
            r['status'] = 'accepted'
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        r.update(status='retryable' if isinstance(exc,(OSError,subprocess.TimeoutExpired)) else 'fatal', reason=str(exc))
    finally:
        r.update(finished_utc=stamp(), process_elapsed_s=monotonic()-start)
        write_json(folder / 'result.json', r)
    return r


def tables(root, m, found):
    raw, summaries, pairs, coverage, missing = [], [], [], [], []
    ss = {}
    for (mid,b), r in found.items():
        xs = [x[1] for x in r['data']['times']]
        ss[mid,b] = stats(xs)
        for rep,sec,kept in r['data']['times']:
            raw.append(dict(run_id=root.name, environment_id=r['environment_id'], measure_id=mid, block_id=b,
                            rep_in_block=rep, attempt_id=r['attempt_id'], time_s=sec, kept=kept))
    for mid, row in m['measures'].items():
        c = Config(**row)
        for b in (1,2):
            if (mid,b) not in found:
                logs = sorted((root/'attempts'/mid/str(b)).glob('*/result.json'))
                reason = read_json(logs[-1]).get('reason',read_json(logs[-1])['status']) if logs else 'not_attempted'
                missing.append(dict(measure_id=mid,block_id=b,reason=reason))
        complete = all((mid,b) in found for b in (1,2))
        pair = dict(measure_id=mid, algo=c.algo,n=c.n,threads=c.threads,complete=complete,gap='',signed_drift='',gap_over_25='')
        if complete:
            a,z = [ss[mid,b]['median_s'] for b in (1,2)]
            pair.update(gap=max(a,z)/min(a,z)-1,signed_drift=z/a-1,gap_over_25=max(a,z)/min(a,z)-1>.25)
            ss[mid,'pooled'] = stats([x[1] for b in (1,2) for x in found[mid,b]['data']['times']])
        pairs.append(pair)
    for (mid,b), s in ss.items():
        c = Config(**m['measures'][mid])
        def baseline(algo, n, p):
            candidates = [other for other,r in m['measures'].items() if
                          (r['algo'],r['n'],r['threads'],r['kind'],r['bind'],r['places'],r['retention']) ==
                          (algo,n,p,c.kind,c.bind,c.places,c.retention) and r['tn'] != 'TN09' and (other,b) in ss]
            return ss[candidates[0],b]['median_s'] if candidates else None
        seq = baseline('seq',c.n,1)
        one = baseline(c.algo,c.n,1)
        weak = baseline(c.algo,c.per_thread,1) if c.per_thread else None
        summaries.append(dict(measure_id=mid,block_id=b,algo=c.algo,n=c.n,threads=c.threads,**s,
                              speedup_seq=seq/s['median_s'] if seq else '',
                              efficiency_seq=seq/s['median_s']/c.threads if seq else '',
                              speedup_self=one/s['median_s'] if one else '',
                              efficiency_self=one/s['median_s']/c.threads if one else '',
                              weak_speedup=weak/s['median_s'] if weak else '',
                              throughput_elements_s=c.n/s['median_s'],effective_bytes_s=16*c.n/s['median_s'],
                              baseline_missing_reason='' if seq else 'no_compatible_baseline_in_this_run_block'))
    rows = check_matrix(root/'protocol'/CSV)
    logical = [r for r in rows if (m['scope'] in ('required','extension-no-tn06','tn06','combined','all') and
               (m['scope'] in ('combined','all') and (m['scope']=='all' or r['tn']!='TN06') or
                m['scope']=='required' and r['request_tier']=='required' or
                m['scope']=='extension-no-tn06' and r['request_tier']=='extension' and r['tn']!='TN06' or
                m['scope']=='tn06' and r['tn']=='TN06')) or
               (m['scope'] in ('smoke','large','profiling') and r['measure_id'] in m['measures'])]
    for r in logical:
        coverage.append(dict(config_id=r['config_id'],measure_id=r['measure_id'],tn=r['tn'],tier=r['request_tier'],
                             block1=(r['measure_id'],1) in found,block2=(r['measure_id'],2) in found,
                             source_in_scope=r['measure_id'] in m['measures'],
                             missing_reason='' if all((r['measure_id'],b) in found for b in (1,2)) else
                             ('source_outside_scope' if r['measure_id'] not in m['measures'] else 'see_missing_measure_block')))
    projected=[]
    for row in logical:
        mid=row['measure_id']; c=locked.config(row)
        for b in (1,2,'pooled'):
            source=next((s for s in summaries if s['measure_id']==mid and s['block_id']==b),None)
            if source is None: continue
            s=dict(source,config_id=row['config_id'],tn=c.tn,per_thread=c.per_thread,
                   alias=row['action']=='reuse')
            if c.tn=='TN04':
                bases=[k for k,v in m['measures'].items() if (v['algo'],v['n'],v['threads'],v['bind'],v['kind'])==
                       (c.algo,c.per_thread,1,c.bind,c.kind) and (k,b) in ss and v['tn']!='TN09']
                s['weak_speedup']=ss[bases[0],b]['median_s']/s['median_s'] if bases else ''
            projected.append(s)
    return dict(raw=raw,statistics=summaries,logical_statistics=projected,pairs=pairs,coverage=coverage,missing=missing)


def export(root,m,found):
    ts = tables(root,m,found)
    for name,rows in ts.items():
        if rows:
            write_csv(root/'summary'/f'{name}.csv', rows[0].keys(), rows)
        else:
            write_csv(root/'summary'/f'{name}.csv', ['empty'], [])
    write_json(root/'summary'/'coverage.json',dict(independent_planned=len(m['measures']),
               measure_blocks_planned=2*len(m['measures']),measure_blocks_complete=len(found),
               independent_complete=sum(p['complete'] for p in ts['pairs']),
               logical_planned=len(ts['coverage']),logical_complete=sum(r['block1'] and r['block2'] for r in ts['coverage']),
               gap_pairs_denominator=sum(p['complete'] for p in ts['pairs']),
               gap_over_25=sum(p['gap_over_25'] is True for p in ts['pairs'])))
    if found:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(max(8,min(24,len(m['measures'])*.25)),5))
        for b in (1,2):
            data=[(i,ss) for i,mid in enumerate(m['measures']) if (ss:=next((s for s in ts['statistics'] if s['measure_id']==mid and s['block_id']==b),None))]
            if data:
                ax.errorbar([i+(b-1)*.15 for i,s in data],[s['median_s'] for i,s in data],
                            yerr=[[s['median_s']-s['q1_s'] for i,s in data],[s['q3_s']-s['median_s'] for i,s in data]],
                            fmt='.',label=f'Block {b}: median / IQR')
        bad=[i for i,p in enumerate(ts['pairs']) if p['gap_over_25'] is True]
        for i in bad: ax.axvline(i,color='red',alpha=.12)
        ax.set(yscale='log',xlabel='Locked measure index (red: Gap >25%)',ylabel='Kernel seconds')
        ax.legend(); fig.tight_layout(); fig.savefig(root/'summary'/'uncertainty.png',dpi=160); plt.close(fig)


def verify(root,m):
    verify_identity(root,m)
    found=accepted(root,m)
    for suite in ('legacy','extended'):
        if not read_json(root/'tests'/f'{suite}.json')['passed']:
            raise ValueError('TN01 suite not passed: '+suite)
    ts=tables(root,m,found)
    for name,rows in ts.items():
        with (root/'summary'/f'{name}.csv').open(newline='') as f:
            actual=list(csv.DictReader(f))
        if actual != [{k:str(v) for k,v in r.items()} for r in rows]:
            raise ValueError('Export differs: '+name)
    print(json.dumps(read_json(root/'summary'/'coverage.json')),flush=True)
    return found


def gate(scope, evidence):
    if scope in ('smoke','large','profiling'): return
    if not evidence: raise ValueError('Official scopes require --gate-run V3 large evidence')
    root,m=existing(evidence)
    found=verify(root,m)
    if m['scope']!='large' or len(found)!=64 or m['runtime']!=runtime() or m['hashes']!=legacy.hashes():
        raise ValueError('Large technical gate incomplete or environment changed')
    if scope in ('tn06','all'):
        raise ValueError('TN06/all blocked: calibration only validates n=2^20,p=4/16; 15-point TN06 not accepted')


def campaign(root,m,limit=None):
    verify_identity(root,m,live=True)
    build(root,m)
    correctness(root,root/'bin',False)
    found=accepted(root,m)
    session=root/'sessions'/uuid4().hex
    session.mkdir(parents=True)
    write_json(session/'before.json',guest_snapshot())
    count=0
    try:
        with sampling(session):
            for b,order in enumerate(m['block_schedules'],1):
                for mid in order:
                    if (mid,b) in found: continue
                    previous=[]
                    for p in (root/'attempts'/mid/str(b)).glob('*/started.json'):
                        result=p.parent/'result.json'
                        previous.append(read_json(result) if result.exists() else {'status':'interrupted'})
                    if any(r['status']=='fatal' for r in previous):
                        raise ValueError('Fatal attempt blocks group: '+mid)
                    if sum(r['status'] in ('retryable','interrupted') for r in previous)>=2:
                        continue
                    r=attempt(root,m,mid,b)
                    count+=1
                    print(f'block={b} {mid}: {r["status"]}',flush=True)
                    if r['status']=='accepted': found[mid,b]=r
                    if r['status']=='fatal': raise ValueError(r['reason'])
                    if limit and count>=limit: return
                # Do not start block 2 before block 1 has all accepted units.
                if b==1 and any((mid,1) not in found for mid in order): return
    finally:
        write_json(session/'after.json',guest_snapshot())
        export(root,m,accepted(root,m))
        write_json(root/'state.json',dict(accepted_blocks=len(accepted(root,m)),planned_blocks=2*len(m['measures']),finished_utc=stamp()))


def existing(rid):
    if Path(rid).name!=rid or '-v3-' not in rid: raise ValueError('Invalid V3 Run ID')
    root=RUNS/rid
    return root,read_json(root/'manifest.json')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='action',required=True)
    sub.add_parser('seal'); sub.add_parser('matrix')
    s=sub.add_parser('run'); s.add_argument('scope',choices=SCOPES); s.add_argument('--execute',action='store_true'); s.add_argument('--gate-run')
    s.add_argument('--stop-after-units',type=int)
    for a in ('resume','status','verify'):
        s=sub.add_parser(a); s.add_argument('run_id')
        if a=='resume': s.add_argument('--stop-after-units',type=int)
    a=p.parse_args()
    if a.action=='seal': seal(); return
    if a.action=='matrix':
        rows=check_matrix(DOCS/CSV)
        print({s:len(selection(s,rows)) for s in SCOPES}); return
    if a.action in ('status','verify'):
        root,m=existing(a.run_id)
        if a.action=='verify': verify(root,m)
        else:
            verify_identity(root,m)
            print(f'{root.name}: {len(accepted(root,m))}/{len(m["measures"])*2} accepted measure/blocks')
        return
    with (RUNS/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if a.action=='run':
            if not a.execute: p.error('Execution requires --execute')
            gate(a.scope,a.gate_run)
            root,m=create(a.scope)
            m['gate_run']=a.gate_run
            write_json(root/'manifest.json',m)
            write_json(root/'manifest-seal.json',{'sha256':digest(root/'manifest.json')})
        else:
            root,m=existing(a.run_id)
            gate(m['scope'],m.get('gate_run'))
        campaign(root,m,a.stop_after_units)
        verify(root,m)


if __name__=='__main__':
    try: main()
    except KeyboardInterrupt: sys.exit(130)
    except (ValueError,OSError,RuntimeError,subprocess.SubprocessError) as e:
        print('V3 ERROR: '+str(e),file=sys.stderr); sys.exit(2)
