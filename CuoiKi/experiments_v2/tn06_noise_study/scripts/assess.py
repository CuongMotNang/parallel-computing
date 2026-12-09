"""Assess the A/A precision gate from the sealed six-session campaign."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import math
import re
import statistics as stat
import sys

sys.dont_write_bytecode=True
from study import (ROOT, COORDS, DESIGNS, SESSIONS, design_hashes, digest, env, parse, preflight_path, process_specs,
                   read_json, read_matrix, row_path, write_csv, write_json)

T95_DF2 = 4.302652729696142
PREFERRED = ("D2","D3","D4")
SESSION_LIMITS = {"each_session_center": .025, "order_effect": .025, "p90_abs": .05, "batch_compatible": .10}


def at_most(value, limit):
    # Ratios formed near unity can move by a few floating-point rounding units.
    return value <= limit or math.isclose(value, limit, rel_tol=0, abs_tol=8*math.ulp(1.0))


def interval(centres):
    if len(centres)!=SESSIONS:
        raise ValueError("The uncertainty interval requires all six sessions across three days")
    days=[stat.mean(centres[i:i+2]) for i in range(0,SESSIONS,2)]
    center=stat.mean(days)
    radius=T95_DF2*stat.stdev(days)/math.sqrt(len(days))
    return dict(point=math.expm1(center), lower=math.expm1(center-radius), upper=math.expm1(center+radius),
                half_log_width=radius, day_centres=days)


def session_metrics(rows, session):
    selected=[r for r in rows if r["session"]==session]
    ordered={first:[r["log_ratio"] for r in selected if r["first"]==first] for first in "AB"}
    if len(selected)!=24 or any(len(ordered[first])!=12 for first in "AB"):
        raise ValueError("Incomplete or unbalanced pairs")
    a,b=(stat.median(ordered[label]) for label in "AB")
    absolute=sorted(abs(r["ratio_minus_one"]) for r in selected)
    center=(a+b)/2
    return dict(session=session,center_log=center,center=math.expm1(center),first_A=math.expm1(a),first_B=math.expm1(b),
                order_difference=abs(math.expm1(a)-math.expm1(b)),p90_abs=absolute[math.ceil(.9*len(absolute))-1])


def required_session_checks(metrics, design, drift):
    checks=dict(each_session_center=at_most(abs(metrics["center"]),SESSION_LIMITS["each_session_center"]),
                order_effect=at_most(metrics["order_difference"],SESSION_LIMITS["order_effect"]),
                p90_abs=at_most(metrics["p90_abs"],SESSION_LIMITS["p90_abs"]))
    if design in ("D3","D4"):
        checks["batch_compatible"]=at_most(abs(drift),SESSION_LIMITS["batch_compatible"])
    return checks


def condition(rows):
    """Full six-session estimate. This function is never used for futility."""
    sessions=[session_metrics(rows,session) for session in range(1,SESSIONS+1)]
    checks=[required_session_checks(r,"D2",0) for r in sessions]
    ci=interval([r["center_log"] for r in sessions])
    gates=dict(ci_inside_noise_margin=at_most(-ci["lower"],.0125) and at_most(ci["upper"],.0125),
               ci_half_log_width=at_most(ci["half_log_width"],math.log1p(.01)))
    gates.update({name:all(c[name] for c in checks) for name in checks[0]})
    return dict(interval=ci,sessions=sessions,gates=gates,passed=all(gates.values()))


def completed_prefix(case):
    completed=[session for session in range(1,SESSIONS+1) if (case/f"session-{session}/finished.json").exists()]
    if completed!=list(range(1,len(completed)+1)):
        raise ValueError("Session completion markers are not contiguous")
    return len(completed)


def load(case, completed):
    m=read_json(case/"manifest.json")
    if m["design"]!=design_hashes() or m["matrix"]!=read_matrix():
        raise ValueError("Matrix or design changed")
    run_id=case.name.removeprefix("aa-")
    seal=preflight_path(run_id)
    if (digest(seal)!=m["preflight_sha256"] or digest(case/"manifest.json")!=read_json(case/"manifest-seal.json")["sha256"]
        or any(digest(case/"build"/k)!=v for k,v in m["binaries"].items())):
        raise ValueError("Manifest or binary changed")
    pairs=[]
    windows=[]
    last_end=None
    previous_marker=None
    resources=[]
    for session in range(1,completed+1):
        root=case/f"session-{session}"
        marker=read_json(root/"finished.json")
        session_env=read_json(root/"environment.json")
        stable=lambda data: {k:v for k,v in data.items() if k not in ("lscpu","boot_id")}
        if stable(session_env)!=stable(m["environment"]):
            raise ValueError("Session environment differs from the manifest")
        peak_rss=0
        min_ram=math.inf
        processes=0
        total_switches=defaultdict(int)
        timed_total=0.0
        for row in (r for r in m["matrix"] if r["session"]==session):
            unit_sizes={}
            for name,mode,schedule,external in process_specs(row):
                folder=row_path(root,row)/name
                start,end=[read_json(folder/(suffix+".json")) for suffix in ("start","end")]
                n,p,k=row["n"],row["p"],row["K"]
                expected=[str(case/"build/paired"),str(n),str(p),str(row["B"]),str(k),"AA",mode,schedule,"study"]
                effective={a:b for a,b in env(p).items() if a.startswith("OMP_")}
                if (end["returncode"]!=0 or digest(folder/"stdout.csv")!=end["stdout_sha256"]
                    or start["args"]!=expected or start["effective"]!=effective
                    or start["memory"]["swap_pages"]!=end["memory"]["swap_pages"]):
                    raise ValueError(f"Invalid process metadata: {folder}")
                started=datetime.fromisoformat(start["utc"]).timestamp()
                ended=datetime.fromisoformat(end["utc"]).timestamp()
                if (ended<started or ended>marker["epoch"] or (last_end is not None and started<last_end)
                    or (previous_marker is not None and started<previous_marker+1800)):
                    raise ValueError("Clock and schedule evidence disagree")
                day=lambda epoch: datetime.fromtimestamp(epoch,timezone.utc).date()
                if previous_marker is not None and ((session%2 and day(started)<=day(previous_marker))
                    or (not session%2 and day(started)!=day(previous_marker))):
                    raise ValueError("Expected sessions in pairs across three UTC dates")
                last_end=ended
                times,usage=parse(folder/"stdout.csv",mode,schedule,k,n,p,row["B"],"AA")
                peak_rss=max(peak_rss,usage["rss_kib"])
                min_ram=min(min_ram,start["memory"]["available"])
                processes+=1
                timed_total+=sum(times.values())
                for name in ("minor_faults","voluntary","involuntary"):
                    total_switches[name]+=usage[name]
                for pos,((pair,label),seconds) in enumerate(times.items()):
                    pair=external if external is not None else pair
                    unit_sizes[pair,label]=seconds
                    windows.append(dict(session=session,block=row["block"],n=n,p=p,design=row["design"],K=k,
                                        pair=pair,label=label,process=name,position=pos,window_s=seconds,
                                        arm_position=1 if label==row["first_labels"][pair] else 2,
                                        per_call_s=seconds/k,**usage))
            for i,first in enumerate(row["first_labels"]):
                a,b=[unit_sizes[i,label] for label in ("A","B")]
                pairs.append(dict(session=session,block=row["block"],n=row["n"],p=row["p"],design=row["design"],
                                  pair=i,first=first,A_s=a,B_s=b,ratio_minus_one=b/a-1,log_ratio=math.log(b/a)))
        previous_marker=marker["epoch"]
        if processes!=224 or not math.isfinite(marker["seconds"]) or marker["seconds"]<timed_total:
            raise ValueError("Invalid session resource accounting")
        resources.append(dict(session=session,elapsed_s=marker["seconds"],timed_s=timed_total,processes=processes,
                              peak_rss_kib=peak_rss,min_available_bytes=min_ram,**total_switches))
    return pairs, windows, resources


def window_summary(windows):
    slots=defaultdict(list)
    for row in windows:
        key=tuple(row[k] for k in ("n","p","design","session","block","label"))
        slots[key].append(row)
    result=[]
    for (n,p,design,session,block,label),items in sorted(slots.items()):
        samples=[r["per_call_s"] for r in items]
        q1,_,q3=stat.quantiles(samples,n=4,method="inclusive")
        result.append(dict(n=n,p=p,design=design,session=session,block=block,label=label,
                           median_window_s=stat.median(r["window_s"] for r in items),median_per_call_s=stat.median(samples),
                           iqr_per_call_s=q3-q1,cv_per_call=stat.stdev(samples)/stat.mean(samples),
                           first_s=stat.median(samples[:len(samples)//2]),last_s=stat.median(samples[len(samples)//2:])))
    return result


def evaluate(pairs,windows,completed):
    if not 1<=completed<=SESSIONS or (len(pairs),len(windows))!=(480*completed,960*completed):
        raise ValueError("Incomplete A/A session prefix")
    if {row["session"] for row in pairs}!=set(range(1,completed+1)):
        raise ValueError("Session labels differ from the prefix")
    groups=defaultdict(list)
    lengths=defaultdict(list)
    for row in pairs:
        groups[row["n"],row["p"],row["design"]].append(row)
    for row in windows:
        lengths[row["n"],row["p"],row["design"],row["session"]].append(row["per_call_s"])
    checkpoints=[]
    failures=[]
    for n,p in COORDS:
        for kind in DESIGNS:
            for session in range(1,completed+1):
                samples=lengths[n,p,kind,session]
                baseline=lengths[n,p,"D2",session]
                if len(samples)!=48 or len(baseline)!=48:
                    raise ValueError("Incomplete paired windows")
                per_call=stat.median(samples)
                drift=per_call/stat.median(baseline)-1
                metrics=session_metrics(groups[n,p,kind],session)
                gates=required_session_checks(metrics,kind,drift)
                checkpoints.append(dict(n=n,p=p,design=kind,**metrics,median_per_call_s=per_call,per_call_drift_vs_D2=drift,
                                        is_candidate=kind in PREFERRED,gates=gates))
                if kind in PREFERRED:
                    failures.extend(dict(n=n,p=p,design=kind,session=session,gate=gate)
                                    for gate,passed in gates.items() if not passed)
    surviving=[kind for kind in PREFERRED if not any(f["design"]==kind for f in failures)]
    full=completed==SESSIONS
    selected=None
    decisions=[]
    if full:
        for n,p in COORDS:
            for kind in DESIGNS:
                tested=condition(groups[n,p,kind])
                ratios=[r["per_call_drift_vs_D2"] for r in checkpoints
                        if (r["n"],r["p"],r["design"])==(n,p,kind)]
                tested.update(n=n,p=p,design=kind,per_call_drift_vs_D2=ratios,
                              batch_compatible=kind not in ("D3","D4") or all(at_most(abs(x),.10) for x in ratios))
                tested["eligible"]=kind in surviving and tested["passed"] and tested["batch_compatible"]
                decisions.append(tested)
        selected=next((kind for kind in surviving if all(r["eligible"] for r in decisions if r["design"]==kind)),None)
    status=("COMPLETE_GO" if selected else "COMPLETE_NO_GO") if full else ("CONTINUE" if surviving else "EARLY_STOP_FUTILITY")
    return dict(status=status,completed_sessions=completed,planned_sessions=SESSIONS,complete_matrix=full,
                survivors=surviving,failures=failures,session_results=checkpoints,design_results=decisions,
                selected_for_M3_proposal=selected,comparisons=dict(pairs=len(pairs),windows=len(windows)),tn06_approved=False)


def assess(case, persist=True):
    completed=completed_prefix(case)
    if not completed:
        raise ValueError("No completed A/A session")
    pairs,windows,resources=load(case,completed)
    report=evaluate(pairs,windows,completed)
    report["resources"]=resources
    if not persist:
        return report
    write_json(case/"AA_DECISION.json",report)
    checkpoint=case/f"session-{completed}"
    write_json(checkpoint/"AA_CHECKPOINT.json",report)
    measured=[r for r in report["session_results"] if r["session"]==completed]
    session_csv=[{k:v for k,v in r.items() if k!="gates"} | r["gates"] for r in measured]
    fields=list(dict.fromkeys(k for r in session_csv for k in r))
    write_csv(checkpoint/"SESSION_RESULTS.csv",fields,session_csv)
    r=resources[-1]
    lines=[f"# A/A {case.name.removeprefix('aa-')}, phiên {completed}", "",
           f"**{report['status']}**. Ma trận hoàn chỉnh {completed}/{SESSIONS} phiên.",
           f"Ứng viên còn đủ điều kiện theo từng phiên: {', '.join(report['survivors']) or 'không còn'}.",
           f"Phiên này có {r['processes']} process, 480 cặp, 960 cửa sổ, 8.256 lời gọi trong timer và 448 warm-up.",
           f"Elapsed {r['elapsed_s']:.2f} s, tổng thời gian cửa sổ {r['timed_s']:.2f} s. RSS lớn nhất {r['peak_rss_kib']/1024:.2f} MiB, "
           f"RAM khả dụng trước process thấp nhất {r['min_available_bytes']/2**30:.2f} GiB.", "",
           "| n | p | Thiết kế | Median AB | Median BA | Trung tâm | Chênh thứ tự (đpt) | P90 | Per-call so D2 | Gate trượt |",
           "|---:|---:|:---|---:|---:|---:|---:|---:|---:|:---|"]
    for item in measured:
        failed=", ".join(k for k,v in item["gates"].items() if not v) or "—"
        lines.append(f"| {item['n']} | {item['p']} | {item['design']} | {item['first_A']:+.2%} | {item['first_B']:+.2%} | "
                     f"{item['center']:+.2%} | {item['order_difference']*100:.2f} | {item['p90_abs']:.2%} | "
                     f"{item['per_call_drift_vs_D2']:+.2%} | {failed} |")
    lines+=["","[CSV đủ độ chính xác](SESSION_RESULTS.csv) · [Quyết định và tài nguyên](AA_CHECKPOINT.json)."]
    (checkpoint/"SESSION_REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    write_csv(case/"paired-ratios.csv",pairs[0].keys(),pairs)
    write_csv(case/"windows.csv",windows[0].keys(),windows)
    descriptive=window_summary(windows)
    write_csv(case/"window-summary.csv",descriptive[0].keys(),descriptive)
    print(f"A/A {report['status']}: {completed}/{SESSIONS} sessions, surviving candidates {', '.join(report['survivors']) or 'none'}")
    return report


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("id")
    a=cli.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}",a.id):
        cli.error("Use a valid experiment ID")
    assess(ROOT/"evidence"/("aa-"+a.id))
