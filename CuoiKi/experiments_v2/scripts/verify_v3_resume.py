"""Resume an intentionally stopped smoke; assert accepted units are immutable."""
import sys
import subprocess
from pathlib import Path
import v3
from storage import digest, write_json

root,m=v3.existing(sys.argv[1])
before=v3.verify(root,m)
assert len(before)==len(m['measures']) and all(b==1 for mid,b in before)
files={str(p.relative_to(root)):digest(p) for p in (root/'attempts').rglob('*') if p.is_file()}
assert not list((root/'attempts').glob('*/2/*/started.json'))
subprocess.run([sys.executable,str(v3.ROOT/'scripts'/'v3.py'),'resume',root.name],check=True)
after=v3.verify(root,m)
assert len(after)==2*len(m['measures'])
assert all(digest(root/p)==sha for p,sha in files.items())
assert len(list((root/'attempts').glob('*/*/*/started.json')))==len(after)
# A second resume must leave every accepted attempt byte-for-byte untouched.
complete={str(p.relative_to(root)):digest(p) for p in (root/'attempts').rglob('*') if p.is_file()}
subprocess.run([sys.executable,str(v3.ROOT/'scripts'/'v3.py'),'resume',root.name],check=True)
assert all(digest(root/p)==sha for p,sha in complete.items())
assert len(list((root/'attempts').glob('*/*/*/started.json')))==len(after)
for mid in m['measures']:
    xs=[x[1] for b in (1,2) for x in after[mid,b]['data']['times']]
    table=v3.tables(root,m,after)
    pooled=next(s for s in table['statistics'] if s['measure_id']==mid and s['block_id']=='pooled')
    assert pooled['median_s']==v3.median(xs) and pooled['samples']==20
write_json(root/'runner-verification.json',dict(passed=True,stopped_after_block1=True,
           resume_unchanged_block1=True,second_resume_no_measurements=True,
           pooled_median_direct_20=True,raw_reps=len(after)*10,attempts=len(after)))
print('V3 resume/pooled verification PASS')
