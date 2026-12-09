"""Derive comparisons for TN06 and additional diagnostic and audit tables."""
import json
import math
import re
import statistics as st
import subprocess

from derive import BASE, OUT, RUN, TABLES, read, write, group_rows

FOLLOW=BASE/"tn06_reviews/20261209T031518Z"
PILOT=BASE/"tn06_redesign/evidence/pilot-review01"
NOISE=BASE/"tn06_noise_study/evidence/aa-noise01"


def median(xs):
    return st.median(map(float,xs))


def tn06():
    results=json.loads((FOLLOW/"confirmation-results.json").read_text())
    calibrations=[]
    for group,rid in (("old_outcomes","20261209T020637Z-v3-profiling-11c5fc35"),("outcomes",results["run_id"])):
        for item in results[group]:
            calibrations.append(dict(run_id=rid,p=item["p"],H1=item["H"][0],H2=item["H"][1],
                gap_v5=item["gaps"]["v5"],gap_instrumented=item["gaps"]["instrumented"],
                max_cv=max(item["cvs"].values()),pass_local=item["passed"],
                failed="|".join(k for k,v in item["checks"].items() if not v)))
    write("tn06_calibration",calibrations)
    wall=read(PILOT/"wall-by-block.csv")
    out=[]
    for (method,),rs in sorted(group_rows(wall,"method").items()):
        out.append(dict(method=method,N=len(rs),min_H=min(float(r["H"]) for r in rs),max_H=max(float(r["H"]) for r in rs),
                        negatives=sum(float(r["H"])<0 for r in rs),in_0_5=sum(0<=float(r["H"])<=.05 for r in rs),
                        max_cv=max(float(r["cv"]) for r in rs),max_gap=max(float(r["gap_within_session"]) for r in rs)))
    write("tn06_review01_methods",out)
    res=[]
    for (method,phase),rs in sorted(group_rows(read(PILOT/"phase-by-block.csv"),"method","phase").items()):
        res.append(dict(method=method,phase=phase,N=len(rs),pass_resolution=sum(r["resolution_pass"]=="True" for r in rs),
                        median_min_s=min(float(r["median"]) for r in rs),median_max_s=max(float(r["median"]) for r in rs),
                        floor_min_s=min(float(r["resolution_min_s"]) for r in rs),floor_max_s=max(float(r["resolution_min_s"]) for r in rs)))
    write("tn06_review01_resolution",res)
    group=[]
    for (kind,),rs in sorted(group_rows(read(PILOT/"group-comparison.csv"),"group").items()):
        group.append(dict(group=kind,N=len(rs),passes=sum(r["passed"]=="True" for r in rs),
                          max_gap=max(float(r["gap"]) for r in rs),max_share_delta=max(float(r["share_difference"]) for r in rs)))
    write("tn06_review01_groups",group)
    decision=json.loads((NOISE/"AA_DECISION.json").read_text())
    assert decision["status"]=="EARLY_STOP_FUTILITY" and not decision["complete_matrix"]
    assert not decision["design_results"] and not decision["survivors"]
    # The archived session CSV overwrites numeric p90_abs with the flag of the same name.
    # The structured checkpoint preserves both. Recompute P90 directly from the paired raw ratios.
    noise=[{k:v for k,v in r.items() if k!="gates"}|{f"pass_{k}":v for k,v in r["gates"].items()}
           for r in decision["session_results"]]
    assert len(noise)==20
    pairs=group_rows(read(NOISE/"paired-ratios.csv"),"n","p","design")
    for r in noise:
        values=sorted(abs(float(p["ratio_minus_one"])) for p in pairs[str(r["n"]),str(r["p"]),r["design"]])
        assert len(values)==24 and values[math.ceil(.90*len(values))-1]==r["p90_abs"]
    write("tn06_noise01",noise)
    write("tn06_noise01_ranges",[dict(design=d,N=len(rs),min_p90=min(float(r["p90_abs"]) for r in rs),
                                     max_p90=max(float(r["p90_abs"]) for r in rs),
                                     p90_passes=sum(r["pass_p90_abs"] for r in rs),
                                     max_abs_per_call_drift=max(abs(float(r["per_call_drift_vs_D2"])) for r in rs))
                                  for (d,),rs in sorted(group_rows(noise,"design").items())])


def other():
    ratios=read(TABLES/"matched_ratios.csv")
    examples=[]
    for (tn,metric,algo),rs in sorted(group_rows([r for r in ratios if r["same_source"]=="False"],"tn","metric","algo").items()):
        for name,key in (("max_pooled",lambda r:float(r["Sp"])),("min_pooled",lambda r:-float(r["Sp"])),
                         ("max_ratio_gap",lambda r:float(r["ratio_gap"]))):
            r=max(rs,key=key)
            examples.append(dict(example=name,**r))
    write("comparison_examples",examples)
    retention=[]
    for (algo,n,retention_pct,metric),rs in sorted(group_rows([r for r in ratios if r["tn"]=="TN10" and
                            r["metric"] in ("compact_seq","fused_vs_par3")],"algo","n","retention","metric").items()):
        retention.append(dict(algo=algo,n=n,retention=retention_pct,metric=metric,N=len(rs),
            median_pooled_ratio=median(r["Sp"] for r in rs),min_pooled_ratio=min(float(r["Sp"]) for r in rs),
            max_pooled_ratio=max(float(r["Sp"]) for r in rs),strict_win=sum(r["robust_faster"]=="True" for r in rs),
            strict_loss=sum(r["robust_slower"]=="True" for r in rs)))
    write("compaction_retention",retention)
    stats=read(TABLES/"logical_timings.csv")
    unique=[r for r in stats if r["action"]=="measure" and r["block_id"] in ("1","2")]
    assert len(unique)==2142
    buckets=[]
    for (tn,algo),rs in sorted(group_rows(unique,"tn","algo").items()):
        buckets.append(dict(tn=tn,algo=algo,processes=len(rs),rep_count=sum(int(r["samples"]) for r in rs),
                            near_8ms=sum(int(r["near_8ms"]) for r in rs),near_16ms=sum(int(r["near_16ms"]) for r in rs),
                            cv_over20=sum(float(r["cv"])>.20 for r in rs)))
    write("timing_windows",buckets)
    source=read(TABLES/"source_pairs.csv")
    write("high_gap_sources",sorted([r for r in source if r["gap_over25"]=="True"],key=lambda r:-float(r["gap"])))
    # Direct assembly check at the same compiled worker boundaries.
    asm=(RUN/"bin/kernels.s").read_text()
    vector=[]
    for f in ("tiled_v5._omp_fn.0","no_simd_pragma._omp_fn.0","no_padding._omp_fn.0"):
        hit=re.search(r"^"+re.escape(f)+r":\n(.*?)^\s*\.size\s+"+re.escape(f)+r",",asm,re.M|re.S)
        if not hit:
            raise ValueError("Missing worker "+f)
        body=hit[1]
        vector.append(dict(worker=f,vpaddq_ymm_lines=sum("vpaddq" in line and "%ymm" in line for line in body.splitlines()),
                           has_ymm_reduce="vpaddq" in body and "%ymm" in body,
                           source="Combined/bin/kernels.s",caveat="static code sites, not dynamic instructions or measured effect"))
    write("assembly_checks",vector)


def report_pdf():
    path=BASE.parent/"report/main.pdf"
    info=subprocess.run(["pdfinfo",str(path)],check=True,text=True,capture_output=True).stdout
    content=subprocess.run(["pdftotext","-layout",str(path),"-"],check=True,text=True,capture_output=True).stdout
    meta=dict(line.split(":",1) for line in info.splitlines() if ":" in line)
    write("current_report_inventory",[dict(relative_path="../../report/main.pdf",pages=int(meta["Pages"]),
              created=meta["CreationDate"].strip(),mentions_i5_1335U="i5-1335U" in content,
              ch5_source_nonempty_lines=len([l for l in (BASE.parent/"report/chapters/ch5_experiments.tex").read_text().splitlines() if l.strip()]),
              ch6_source_nonempty_lines=len([l for l in (BASE.parent/"report/chapters/ch6_conclusion.tex").read_text().splitlines() if l.strip()]))])


if __name__=="__main__":
    tn06()
    other()
    report_pdf()
