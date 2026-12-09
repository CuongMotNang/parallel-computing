"""Read-only gate checks plus delivery/preservation receipt; starts no campaigns."""
from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import v3
from storage import read_json,digest,write_json
large=sys.argv[1]
for scope in ('required','extension-no-tn06','combined'):
    v3.gate(scope,large)
blocked=[]
for scope in ('tn06','all'):
    try: v3.gate(scope,large)
    except ValueError as e: blocked.append(dict(scope=scope,reason=str(e)))
    else: raise AssertionError('Ungated TN06 allowed')
first=read_json(v3.RUNS/'20261209T015351Z-v3-smoke-0e0a9744'/'manifest.json')
preserved={k:sha for k,sha in first['hashes'].items() if Path(k).name not in ('v3.py','test_v3.py')}
assert all(digest(ROOT.parent/k)==sha for k,sha in preserved.items())
required=['EXPERIMENT_PROTOCOL_V3.md','FINAL_EXPERIMENT_MATRIX_V3.csv','V3_RUNNER_VERIFICATION.md',
          'V3_LARGE_WORKLOAD_REPORT.md','V3_PROFILING_OVERHEAD.md','V3_RESOURCE_ESTIMATE.md',
          'V3_GO_NO_GO.md','V3_EXECUTION_GUIDE.md']
assert all((ROOT/'docs'/n).stat().st_size>100 for n in required)
assert len(list((v3.RUNS/large/'attempts').glob('*/*/*/started.json')))==64
write_json(ROOT/'docs'/'V3_DELIVERY_CHECK.json',dict(passed=True,preserved_preexisting_source_files=len(preserved),
           v1_matrix_sha256=digest(v3.DOCS/v3.locked.CSV_NAME),v3_seal=read_json(v3.SEAL),
           official_scope_gate_pass=['required','extension-no-tn06','combined'],blocked=blocked,
           large_exactly_64_attempts=True,full_v3_started=False))
paths=[ROOT/'docs'/n for n in required]+[ROOT/'protocol'/'v3-lock.json']
paths += [p for p in (ROOT/'scripts').iterdir() if p.name.startswith(('v3','test_v3','verify_v3','sample_windows_v3')) and p.is_file()]
paths += [p for p in (ROOT/'tools_v3').iterdir() if p.is_file()]
(ROOT/'docs'/'V3_SHA256SUMS.txt').write_text(''.join(f'{digest(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in sorted(paths)),encoding='utf-8')
print('Delivery/preservation/gates PASS; no Full V3 started')
