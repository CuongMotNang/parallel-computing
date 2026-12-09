import sys,tempfile,shutil,json
from pathlib import Path
rootbase=Path('/mnt/c/Users/Cuongdz/parallel-computing/CuoiKi/experiments_v2')
sys.path.insert(0,str(rootbase/'scripts'))
import v3
from storage import write_json,read_json
root,m=v3.existing(sys.argv[1])
found=v3.verify(root,m)
checks={}
with tempfile.TemporaryDirectory() as td:
    scratch=Path(td)/root.name
    shutil.copytree(root,scratch)
    tests=[('binary',scratch/'bin'/'bench'),('source',scratch/'source'/'experiments_v2'/'src'/'bench.c'),
           ('matrix',scratch/'protocol'/v3.CSV),('raw',next((scratch/'attempts').glob('*/*/*/stdout.txt')))]
    for label,path in tests:
        original=path.read_bytes(); path.write_bytes(original+b'\n')
        try:
            v3.verify(scratch,m)
        except ValueError as exc: checks[label]=str(exc)
        else: raise AssertionError('tamper undetected: '+label)
        finally: path.write_bytes(original)
    path=next((scratch/'attempts').glob('*/*/*/result.json'))
    orig=path.read_bytes(); record=read_json(path); record['run_id']='wrong-run'; write_json(path,record)
    try: v3.verify(scratch,m)
    except ValueError as exc: checks['provenance']=str(exc)
    else: raise AssertionError('provenance tamper undetected')
    finally: path.write_bytes(orig)
    v3.verify(scratch,m)
    # Direct one-block export scenario on actual data, without touching original evidence.
    single={k:r for k,r in found.items() if k[1]==1}
    ts=v3.tables(root,m,single)
    assert not any(s['block_id']=='pooled' for s in ts['statistics'])
    assert all(p['gap']=='' and not p['complete'] for p in ts['pairs'])
    assert len(ts['missing'])==len(m['measures'])
    checks['actual_missing_block']='per-block retained; no pooled/Gap; all missing reasons present'
write_json(root/'integrity-audit.json',dict(passed=True,checks=checks,scratch_only=True))
print(json.dumps(checks))
