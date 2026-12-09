"""Meaningful V3 storage/statistics/lock regressions; Linux/WSL only."""
import copy
import tempfile
from pathlib import Path
from statistics import median
import unittest
import v3
from storage import write_json


class V3Tests(unittest.TestCase):
    def test_locks_aliases_and_scopes(self):
        rows=v3.check_matrix(v3.DOCS/v3.CSV)
        self.assertEqual(sum(r['action']=='reuse' for r in rows),352)
        self.assertEqual([len(v3.selection(s,rows)) for s in v3.SCOPES[:5]],[869,202,15,1071,1086])
        for b in (1,2):
            by={r['config_id']:r for r in rows}
            self.assertTrue(all((v3.key(v3.locked.config(r)),b)==(v3.key(v3.locked.config(by[r['measure_id']])),b) for r in rows))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'matrix.csv'; p.write_bytes((v3.DOCS/v3.CSV).read_bytes()+b'\n')
            with self.assertRaisesRegex(ValueError,'SHA-256'): v3.check_matrix(p)

    def test_statistics_and_quality(self):
        a=[1.0]*9+[100.0]; b=[2.0]*6+[3.0]*4
        self.assertNotEqual(median(a+b),(median(a)+median(b))/2)
        s=v3.stats(a+b)
        self.assertEqual(s['median_s'],median(a+b))
        self.assertEqual(s['samples'],20)
        self.assertGreater(s['cv'],.2)
        self.assertTrue(s['cv_over_20'])
        self.assertEqual(v3.stats(list(range(1,11)))['iqr_s'],4.5)
        self.assertEqual(v3.stats([1.0]*10)['cv'],0)

    def test_missing_block_and_no_alias_samples(self):
        rows=v3.check_matrix(v3.DOCS/v3.CSV)
        mid,c=v3.selection('smoke',rows)[0]
        m={'scope':'smoke','measures':{mid:v3.asdict(c)}}
        r={'environment_id':'test','attempt_id':'one','data':{'times':[[i,float(i+1),0] for i in range(10)]}}
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); (root/'protocol').mkdir()
            v3.shutil.copyfile(v3.DOCS/v3.CSV,root/'protocol'/v3.CSV)
            ts=v3.tables(root,m,{(mid,1):r})
            self.assertEqual(len(ts['raw']),10)
            self.assertEqual(len(ts['statistics']),1)
            self.assertFalse(ts['pairs'][0]['complete'])
            self.assertEqual(ts['pairs'][0]['gap'],'')
            self.assertEqual(ts['missing'][0]['block_id'],2)
            both=v3.tables(root,m,{(mid,1):r,(mid,2):r})
            self.assertEqual(len(both['raw']),20)
            self.assertEqual(both['pairs'][0]['gap'],0)
            self.assertEqual(both['pairs'][0]['signed_drift'],0)
            self.assertEqual(len(both['statistics']),3)
            slow=copy.deepcopy(r)
            slow['data']['times']=[[i,sec*2,k] for i,sec,k in r['data']['times']]
            drift=v3.tables(root,m,{(mid,1):r,(mid,2):slow})
            self.assertEqual(drift['pairs'][0]['gap'],1)
            self.assertEqual(drift['pairs'][0]['signed_drift'],1)
            self.assertTrue(drift['pairs'][0]['gap_over_25'])
            self.assertEqual(len(drift['raw']),20)  # flags never discard valid reps

    def test_gate_version_isolation(self):
        with tempfile.TemporaryDirectory() as t:
            with self.assertRaisesRegex(ValueError,'Not a V3'):
                v3.verify_identity(Path(t),{'schema':1})
        with self.assertRaises(ValueError): v3.gate('required',None)
        self.assertEqual(v3.locked.SHA256,'f4d77efb39169343650009779fbed909cbf4ea07e63e2d5036f93523c65358c5')


if __name__=='__main__': unittest.main(verbosity=2)
