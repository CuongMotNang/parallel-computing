"""Recompute the review01 diagnosis from all summary CSVs and raw process CSVs."""
from collections import Counter
import csv
import math
import statistics as stat
import sys

sys.dont_write_bytecode=True
from study import ROOT, REVIEW, COORDS, digest, read_json, write_json


def rows(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle,strict=True))


def original_hash_check():
    names=set()
    for line in (REVIEW/"SHA256SUMS.txt").read_text().splitlines():
        sha,name=line.split("  ",1)
        if digest(REVIEW/name)!=sha:
            raise ValueError(f"review01 evidence changed: {name}")
        names.add(name)
    actual={p.relative_to(REVIEW).as_posix() for p in REVIEW.rglob("*") if p.is_file() and p.name!="SHA256SUMS.txt"}
    if names!=actual:
        raise ValueError("review01 evidence inventory differs")
    return len(names)


def main():
    count=original_hash_check()
    wall,phase,group,criteria=(rows(REVIEW/(name+".csv")) for name in
                              ("wall-by-block","phase-by-block","group-comparison","criteria-by-coordinate"))
    manifest=read_json(REVIEW/"manifest.json")
    assert len(wall)==80 and len(phase)==96 and len(group)==32
    assert len(criteria)>0
    summary={}
    for method in ("M0","M1","M2","M3","M4"):
        data=[r for r in wall if r["method"]==method]
        hs=[float(r["H"]) for r in data]
        summary[method]=dict(H_range=[min(hs),max(hs)],negative_H=sum(x<0 for x in hs),
              H_0_to_5=sum(0<=x<=.05 for x in hs),max_cv=max(float(r["cv"]) for r in data),
              max_gap=max(float(r["gap_within_session"]) for r in data),
              max_cross_session_gap=max(float(r["gap_same_block_across_sessions"]) for r in data))
    per_coord=[]
    raw_reps=0
    baseline=[]
    for row in manifest["matrix"]:
        session,block,order,method=(row[k] for k in ("session","block","order","method"))
        path=REVIEW/f"session-{session}"/f"block-{block}"/f"{order:02d}-{method}"/"stdout.csv"
        with path.open(newline="") as f:
            seconds=[float(r[2]) for r in csv.reader(f,strict=True) if r[0]=="TIME"]
        record=next(r for r in wall if tuple(map(int,(r["n"],r["p"],r["session"],r["block"])))==
                    (row["n"],row["p"],session,block) and r["method"]==method)
        if len(seconds)!=10 or stat.median(seconds)!=float(record["median"]):
            raise ValueError("Raw timing does not reproduce median")
        raw_reps += len(seconds)
        if method=="M0":
            baseline.append(dict(n=row["n"],p=row["p"],session=session,block=block,
                                 paired_time=list(zip(seconds[::2],seconds[1::2]))))
    for n,p in COORDS:
        pairs=[pair for r in baseline if (r["n"],r["p"])==(n,p) for pair in r["paired_time"]]
        ratios=[y/x-1 for x,y in pairs]
        per_coord.append(dict(n=n,p=p,illustrative_adjacent_pairs=len(pairs),median_later_over_earlier=stat.median(ratios),
                              p90_abs=sorted(map(abs,ratios))[math.ceil(.9*len(pairs))-1],
                              max_abs=max(map(abs,ratios)),
                              M0_median_range_s=[f(float(r["median"]) for r in wall if
                                 r["method"]=="M0" and (int(r["n"]),int(r["p"]))==(n,p)) for f in (min,max)]))
    resolution=Counter((r["method"],r["phase"]) for r in phase if r["resolution_pass"]=="True")
    gate_fail=Counter((r["method"],r["criterion"]) for r in criteria if r["passed"]=="False")
    edges={k:[r for r in group if r["group"]==k] for k in ("pre_scan","scan")}
    # Expected time based on M0 medians only, excludes setup/warm-up/guards and is not the budget.
    modeled_seconds=sum(stat.median([float(r["median"]) for r in wall if r["method"]=="M0" and
                        (int(r["n"]),int(r["p"]))==(n,p)])*6*2*12*2*(1+1+1+8+32) for n,p in COORDS)
    report=dict(verified_files=count,csv_rows=dict(wall=len(wall),phase=len(phase),group=len(group),criteria=len(criteria)),
                raw_reps=raw_reps,methods=summary,baseline_per_coord=per_coord,
                descriptive_only="Adjacent pairs are constructed after review01 from 16 M0 processes. Order isn't balanced.",
                resolution={f"{m}.{k}":resolution[m,k] for m,k in sorted({(r["method"],r["phase"]) for r in phase})},
                group_matches={k:sum(r["passed"]=="True" for r in rs) for k,rs in edges.items()},
                group_max_share_delta={k:max(float(r["share_difference"]) for r in rs) for k,rs in edges.items()},
                gate_failures={f"{m}.{k}":v for (m,k),v in gate_fail.items()},timed_only_projection_s=modeled_seconds)
    write_json(ROOT/"evidence/review01-diagnosis.json",report)
    print(ROOT/"evidence/review01-diagnosis.json")


if __name__=="__main__":
    main()
