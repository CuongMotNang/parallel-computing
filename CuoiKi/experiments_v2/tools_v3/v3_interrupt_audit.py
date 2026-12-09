"""Actual SIGINT during a small runner smoke unit, isolated from campaign data."""
import sys,tempfile,multiprocessing,os,signal,time
from pathlib import Path
ROOT=Path('/mnt/c/Users/Cuongdz/parallel-computing/CuoiKi/experiments_v2')
sys.path.insert(0,str(ROOT/'scripts'))
import v3
from storage import read_json,write_json
root,m=v3.existing(sys.argv[1])
c=v3.Config('TN02','scan','hillis_steele',2**20,16,bind='spread')
mid='V3-'+c.id
with tempfile.TemporaryDirectory(prefix='v3-interrupt-') as td:
    scratch=Path(td); (scratch/'bin').symlink_to(root/'bin',target_is_directory=True)
    small={**m,'measures':{mid:v3.asdict(c)}}
    def worker():
        try: v3.attempt(scratch,small,mid,1)
        except KeyboardInterrupt: pass
    p=multiprocessing.get_context('fork').Process(target=worker)
    p.start()
    deadline=time.monotonic()+10
    while not list((scratch/'attempts').glob('*/*/*/stdout.txt')):
        if not p.is_alive() or time.monotonic()>deadline: raise AssertionError('No live attempt')
        time.sleep(.001)
    os.kill(p.pid,signal.SIGINT); p.join(10)
    if p.is_alive(): p.kill(); raise AssertionError('SIGINT did not terminate unit')
    old=list((scratch/'attempts').glob('*/*/*/result.json'))
    assert len(old)==1 and read_json(old[0])['status']=='interrupted', [read_json(x) for x in old]
    before=old[0].read_bytes()
    result=v3.attempt(scratch,small,mid,1)
    assert result['status']=='accepted' and len(result['data']['times'])==10
    assert old[0].read_bytes()==before and result['attempt_id']!=read_json(old[0])['attempt_id']
    accepted=v3.accepted(scratch,small)
    assert len(accepted)==1
    write_json(root/'interrupt-audit.json',dict(passed=True,actual_sigint=True,
               interrupted_attempt_retained=True,new_attempt_whole_10_reps=True,no_rep_stitching=True,
               workload='runner smoke Hillis-Steele n=2^20,p=16',scratch_only=True))
    print('Actual SIGINT: interrupted attempt retained, new complete attempt accepted, no stitching: PASS')
