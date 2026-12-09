"""Recompute technical validation and the proposed pilot decision from stored units."""
import argparse
from datetime import datetime
import math
import statistics as stat
import sys

sys.dont_write_bytecode = True
from study import ROOT, PILOT_LOCK, B, COORDS, REPS, calculate, design_hashes, digest, env, parse, read_json, read_matrix, row_folder, write_json

PHASE_NAMES = {"M2": ("reduce","barrier","offset","scan"), "M3": ("pre_scan","scan")}
GROUP_NAMES = ("pre_scan","scan")


def gap(values):
    return max(values)/min(values)-1 if min(values)>0 else math.inf


def fractions(values):
    total = sum(values)
    return [v/total for v in values] if total>0 else [0]*len(values)


def assert_close_shares(vectors, limit):
    return all(max(column)-min(column)<=limit for column in zip(*vectors))


def assess(root):
    rows = read_matrix()
    m = read_json(root/"manifest.json")
    if m["matrix"] != rows or m["design"] != design_hashes():
        raise ValueError("Design, sources or matrix have changed")
    if m.get("review_lock_sha256") and digest(PILOT_LOCK) != m["review_lock_sha256"]:
        raise ValueError("Review design lock changed")
    if any(digest(root/"build"/name)!=sha for name,sha in m["binary"].items()):
        raise ValueError("Binary hash mismatch")
    markers=[read_json(root/f"session-{s}"/"finished.json") for s in (1,2)]
    for marker in markers:
        if marker["rows"] != 40:
            raise ValueError("Session incomplete")
    timers={}
    for s in (1,2):
        directory = root/f"session-{s}"/"timer"
        timers[s] = read_json(directory/"summary.json")
        for p in (4,16):
            if digest(directory/f"p{p}.csv")!=timers[s][str(p)]["sha256"]:
                raise ValueError("Timer probe evidence changed")
    data={}
    last_end=None
    for row in rows:
        s,b,method,n,p=(row[k] for k in ("session","block","method","n","p"))
        folder=row_folder(root,row)
        started=read_json(folder/"start.json")
        end=read_json(folder/"end.json")
        expected=[str(root/"build"/"bench"),method,str(n),str(p),str(B),str(REPS),"pilot"]
        effective={k:v for k,v in env(p).items() if k.startswith("OMP_")}
        if (started["args"]!=expected or started["effective_openmp"]!=effective or end["returncode"]!=0 or
            started["memory"]["swap_pages"]!=end["memory"]["swap_pages"] or
            digest(folder/"stdout.csv")!=end["stdout_sha256"]):
            raise ValueError(f"Unit provenance mismatch: {folder}")
        start_time = datetime.fromisoformat(started["started_utc"])
        end_time = datetime.fromisoformat(end["finished_utc"])
        if end_time < start_time or (last_end is not None and start_time < last_end):
            raise ValueError("Observed unit order differs from matrix")
        if s==2 and start_time.timestamp() < markers[0]["epoch"]+600:
            raise ValueError("Observed session interval was under ten minutes")
        last_end=end_time
        data[s,b,n,p,method]=parse(folder/"stdout.csv",method,n,p,B,REPS)
    slots=[(s,b) for s in (1,2) for b in (1,2)]
    decisions=[]
    for n,p in COORDS:
        board={}
        means={}
        groups={}
        for method in ("M0","M1","M2","M3","M4"):
            trials=[data[s,b,n,p,method] for s,b in slots]
            stats=[calculate(r["times"]) for r in trials]
            base=[stat.median(data[s,b,n,p,"M0"]["times"]) for s,b in slots]
            h=[r["median"]/ref-1 for r,ref in zip(stats,base)]
            gaps=[gap([r["median"] for r in stats[i:i+2]]) for i in (0,2)]
            across=[gap([stats[i]["median"],stats[i+2]["median"]]) for i in (0,1)]
            gate=dict(gap=all(g<=.25 for g in gaps),
                      cv=all(r["cv"]<=.20 for r in stats),
                      across_sessions_gap=all(g<=.25 for g in across))
            diagnostics = {}
            if method in ("M2","M3"):
                gate.update(overhead=all(0<=x<=.05 for x in h),
                            overhead_drift=max(h)-min(h)<=.10)
                stats_by_phase=[list(map(calculate,zip(*r["phase_means"].values()))) for r in trials]
                phase_medians=[[x["median"] for x in block] for block in stats_by_phase]
                shares=[fractions(block) for block in phase_medians]
                resolution = []
                for (s,b),r,phase_stats in zip(slots,trials,stats_by_phase):
                    clock_floor = max(r["tick"],timers[s][str(p)]["p99_s"])
                    for name, item in zip(PHASE_NAMES[method], phase_stats, strict=True):
                        resolution.append(dict(session=s,block=b,phase=name,median_s=item["median"],
                                               minimum_s=20*clock_floor,passed=item["median"]>=20*clock_floor))
                gate["phase_resolution"]=all(item["passed"] for item in resolution)
                gate["phase_cv"]=all(x["cv"] is not None and x["cv"]<=.20 for block in stats_by_phase for x in block)
                gate["phase_gap"]=all(gap(column)<=.25 for column in zip(*phase_medians))
                gate["phase_share_drift"]=assert_close_shares(shares,.05)
                means[method]=phase_medians
                groups[method]=[[stat.median(column) for column in zip(*r["phase_group_means"].values())] for r in trials]
                parity_gaps = [[gap([stat.median([r["phase_means"][i][j] for i in range(0,REPS,2)]),
                                    stat.median([r["phase_means"][i][j] for i in range(1,REPS,2)])])
                                for j in range(len(r["phase_means"][0]))] for r in trials]
                gate["sample_balance"]=all(x<=.25 for block in parity_gaps for x in block)
                diagnostics.update(abs_H=[abs(x) for x in h], resolution=resolution, parity_gaps=parity_gaps,
                                   group_names=GROUP_NAMES, group_medians=groups[method],
                                   group_shares=[fractions(block) for block in groups[method]])
            if method=="M4":
                gate["sham_overhead"]=all(abs(x)<=.05 for x in h)
            board[method]=dict(gate=gate,H=h,block_stats=stats,gaps=gaps,across_sessions_gaps=across)
            if method in means:
                board[method].update(phase_names=PHASE_NAMES[method],phase_medians=means[method],
                                     phase_stats=stats_by_phase,phase_shares=shares,diagnostics=diagnostics)
        comparisons=[]
        for (s,b),a,z in zip(slots,groups["M2"],groups["M3"],strict=True):
            for name,x,y,share_a,share_z in zip(GROUP_NAMES,a,z,fractions(a),fractions(z),strict=True):
                delta=abs(share_a-share_z)
                median_gap=gap([x,y])
                comparisons.append(dict(session=s,block=b,group=name,M2_median_s=x,M3_median_s=y,
                                        M2_share=share_a,M3_share=share_z,share_difference=delta,
                                        gap=median_gap,passed=median_gap<=.15 and delta<=.05))
        match=all(item["passed"] for item in comparisons)
        accepted=match and all(all(board[k]["gate"].values()) for k in ("M0","M2","M3","M4"))
        decisions.append(dict(n=n,p=p,candidates_agree=match,phase_group_comparisons=comparisons,
                              pilot_coordinate_go=accepted,methods=board))
    go=all(r["pilot_coordinate_go"] for r in decisions)
    report=dict(pilot_go=go,selected_for_further_validation="M2" if go else None,tn06_approved=False,
                scope="Pilot coordinates only",coordinates=decisions,
                M4_limit="Same M2 worker, branch, indirect call and record store. Dummy target excludes clock reading but retains sampling and call/store effects. Differences are not additive causal components.")
    write_json(root/"pilot-assessment.json",report)
    print(f"Pilot {'GO for further validation' if go else 'NO-GO'}; see {root/'pilot-assessment.json'}")


if __name__=="__main__":
    import re
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("id")
    args=cli.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}",args.id):
        cli.error("Use a valid study ID")
    assess(ROOT/"evidence"/("pilot-"+args.id))
