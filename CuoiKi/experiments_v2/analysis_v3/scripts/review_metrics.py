"""Final review tables and independent verification against Combined raw and matrix."""
from collections import Counter, defaultdict
import json
import math
import statistics as st

from derive import RID, RUN, TABLES, B0, group_rows, read, write


def truth(row,key):
    return row[key]=="True"


def near(a,b):
    return math.isclose(a,b,rel_tol=2e-12,abs_tol=2e-15)


def raw_stats(values):
    q1,_,q3=st.quantiles(values,method="inclusive")
    return st.median(values),st.stdev(values)/st.mean(values),q1,q3


def pair_audit(ratios):
    matrix={r["config_id"]:r for r in read(RUN/"protocol/FINAL_EXPERIMENT_MATRIX_V3.csv")}
    samples=defaultdict(dict)
    for r in read(RUN/"summary/raw.csv"):
        assert r["run_id"]==RID
        key=r["measure_id"],int(r["block_id"])
        assert int(r["rep_in_block"]) not in samples[key]
        samples[key][int(r["rep_in_block"])]=float(r["time_s"])
    assert len(samples)==2142 and all(set(v)==set(range(10)) for v in samples.values())
    sources={k for k,_ in samples}
    assert len(sources)==1071
    assert sum(r["action"]=="reuse" and r["tn"]!="TN06" for r in matrix.values())==352
    assert sum(r["tn"]!="TN06" for r in matrix.values())==1423
    stats={mid:{b:raw_stats(list(samples[mid,b].values())) for b in (1,2)}|
               {"pooled":raw_stats(list(samples[mid,1].values())+list(samples[mid,2].values()))} for mid in sources}
    comparisons=[]
    for r in ratios:
        a,z=(matrix[r[k]] for k in ("config_id","baseline_config_id"))
        m=r["metric"]
        def equal(*keys):
            return all(a[k]==z[k] for k in keys)
        assert a["tn"]==z["tn"]==r["tn"] and r["run_id"]==RID
        assert (a["measure_id"],z["measure_id"])==(r["measure_id"],r["baseline_measure_id"])
        assert equal("wait_policy","places","dataset_seed","retention","affinity_probe")
        assert a["tn"]=="TN09" or equal("bind")
        if m in ("seq","compact_seq"):
            assert z["algo"]=="seq" and z["threads"]=="1" and equal("kind","n","block")
            assert equal("timing_scope") or (a["algo"]=="omp_scan" and z["timing_scope"]=="kernel")
        elif m in ("self","compact_self"):
            assert equal("n","kind","algo","block","timing_scope") and z["threads"]=="1"
        elif m=="weak":
            assert equal("algo","kind","block","per_thread","timing_scope")
            assert z["threads"]=="1" and z["n"]==a["per_thread"] and int(a["n"])==int(a["threads"])*int(a["per_thread"])
        elif m=="default_B":
            assert a["algo"]==z["algo"]=="blocked_opt" and z["block"]==str(B0)
            assert equal("n","threads","timing_scope","kind")
        elif m=="copy":
            assert z["algo"]=="copy" and equal("n","threads","timing_scope","kind","block")
        elif m.startswith("bind_"):
            assert z["bind"]==m[5:] and a["bind"]!=z["bind"] and a["affinity_probe"]=="1"
            assert equal("n","threads","algo","block","kind","timing_scope")
        elif m=="fused_vs_par3":
            assert (a["algo"],z["algo"])==("fused","par3")
            assert equal("n","threads","block","kind","timing_scope")
        else:
            steps={
                "step_v1_tiling":("v1","v0"),"step_v2_padding":("v2","v1"),"step_v3_pragma":("v3","v2"),
                "step_v4_private_offsets":("v4","v3"),"step_v5_double_buffer":("v5","v4"),
                "v5_vs_original":("v5","blocked_opt"),"v5_vs_v0":("v5","v0"),
            }
            drops={"tiling":"no_tiling","padding":"no_padding","pragma":"no_simd_pragma",
                   "private_offsets":"no_private_offsets","double_buffer":"no_double_buffer"}
            expected=("v5",drops[m[5:]]) if m.startswith("drop_") else steps[m]
            assert (a["algo"],z["algo"])==expected and equal("n","threads","block","timing_scope")
        x,y=[stats[t["measure_id"]] for t in (a,z)]
        ax=[x[b][0] for b in (1,2)]
        ay=[y[b][0] for b in (1,2)]
        gap=lambda values:max(values)/min(values)-1
        low_gap=gap(ax)<=.25 and gap(ay)<=.25
        quality=low_gap and all(t[b][1]<=.20 for t in (x,y) for b in (1,2))
        strict=quality and max(ax)<min(ay) and all(x[b][3]<y[b][2] for b in (1,2))
        reverse=quality and max(ay)<min(ax) and all(y[b][3]<x[b][2] for b in (1,2))
        s1,s2,sp=[y[b][0]/x[b][0] for b in (1,2,"pooled")]
        for k,v in dict(S1=s1,S2=s2,Sp=sp,ratio_lo=min(ay)/max(ax),ratio_hi=max(ay)/min(ax),
                        ratio_gap=gap([s1,s2]),signed_ratio_drift=s2/s1-1).items():
            assert near(float(r[k]),v),(r["config_id"],m,k)
        if m in ("seq","self","compact_seq","compact_self"):
            for key,s in zip(("E1","E2","Ep"),(s1,s2,sp)):
                assert near(float(r[key]),s/int(a["threads"])),(r["config_id"],m,key)
        for k,v in dict(both_gap_ok=low_gap,both_quality_ok=quality,robust_faster=strict,robust_slower=reverse,
                        faster_both=min(s1,s2)>1,slower_both=max(s1,s2)<1,sign_flip=(s1-1)*(s2-1)<0).items():
            assert truth(r,k)==v,(r["config_id"],m,k)
        comparisons.append(dict(tn=r["tn"],metric=m))
    assert len(ratios)==2229 and not read(TABLES/"missing_baselines.csv")
    exceptions=read(TABLES/"legacy_baseline_exceptions.csv")
    assert len(exceptions)==495 and len({r["config_id"] for r in exceptions})==165
    assert all(r["action"]=="do_not_use" and matrix[r["config_id"]]["block"]!=str(B0) for r in exceptions)
    assert not any(r["tn"]=="TN07" and r["metric"]=="self" for r in ratios)
    write("final_baseline_audit",[dict(tn=tn,metric=metric,verified=N) for (tn,metric),N in sorted(Counter((r["tn"],r["metric"]) for r in comparisons).items())])
    return stats


def tn10(ratios,stats):
    fused=[r for r in ratios if r["metric"]=="fused_vs_par3"]
    assert len(fused)==108 and sum(truth(r,"faster_both") for r in fused)==108 and sum(truth(r,"robust_faster") for r in fused)==76
    write("tn10_fused_par3_grid",[r|{f"{label}_median{b}_ms":stats[mid][key][0]*1000
             for label,mid in (("fused",r["measure_id"]),("par3",r["baseline_measure_id"]))
             for b,key in ((1,1),(2,2),("p","pooled"))} for r in fused])
    out=[]
    for keys in ((),("n",),("p",),("retention",),("n","p"),("n","retention"),("p","retention")):
        for coords,items in sorted(group_rows(fused,*keys).items(),key=lambda row:tuple(map(int,row[0]))):
            values=[float(r["Sp"]) for r in items]
            q1,_,q3=st.quantiles(values,method="inclusive")
            out.append(dict(group=" × ".join(keys) or "all",**dict(zip(keys,coords)),coordinates=len(items),
                            minimum=min(values),q1=q1,median=st.median(values),q3=q3,iqr=q3-q1,maximum=max(values),
                            both_blocks_faster=sum(truth(r,"faster_both") for r in items),
                            robust_faster=sum(truth(r,"robust_faster") for r in items)))
    write("tn10_fused_par3_groups",out)
    seq=[]
    for r in ratios:
        if r["metric"]!="compact_seq":
            continue
        a,z=[stats[r[k]] for k in ("measure_id","baseline_measure_id")]
        seq.append(r|{f"{name}_ms{b}":values[key][0]*1000 for name,values in (("algo",a),("seq",z))
                      for b,key in ((1,1),(2,2),("p","pooled"))})
    assert len(seq)==216
    write("tn10_absolute_vs_seq",seq)


def scaling(ratios):
    efficiency=[r for r in ratios if r["tn"] in ("TN02","TN03") and r["metric"] in ("seq","self")]
    write("tn02_tn03_efficiency",efficiency)
    regimes=[]
    for (algo,p),points in sorted(group_rows([r for r in efficiency if r["tn"]=="TN02" and r["metric"]=="seq" and r["algo"]!="seq"],"algo","p").items()):
        ordered=sorted(points,key=lambda r:int(r["n"]))
        proven=[int(r["n"]) for r in ordered if truth(r,"robust_faster")]
        consecutive=[]
        for n in proven:
            if consecutive and consecutive[-1][-1]*2==n:
                consecutive[-1].append(n)
            else:
                consecutive.append([n])
        regimes.append(dict(algo=algo,p=p,tested=len(ordered),strict_wins=len(proven),
                            tested_powers_won="|".join(str(n.bit_length()-1) for n in proven),
                            consecutive_tested_power_ranges="|".join(f"{g[0].bit_length()-1}:{g[-1].bit_length()-1}" for g in consecutive)))
    write("tn02_strict_win_regions",regimes)
    penalty=[]
    for r in read(TABLES/"scaling_increments.csv"):
        penalty.append(r|dict(time_increase1=1/float(r["S1"])-1,time_increase2=1/float(r["S2"])-1,
                              time_increase_p=1/float(r["Sp"])-1))
    write("tn03_thread_penalties",penalty)
    weak=read(TABLES/"weak_scaling.csv")
    assert len(weak)==60
    for r in weak:
        for b in (1,2):
            assert near(float(r[f"aggregate_scaling{b}"]),int(r["p"])*float(r[f"S{b}"]))


def tn07(stats):
    out=[]
    for r in read(TABLES/"block_choice.csv"):
        n,p,B=map(int,(r["n"],r["p"],r["B"]))
        tile=p*B
        K=(n+tile-1)//tile
        tail=n-(K-1)*tile
        a=stats[r["measure_id"]]
        out.append(r|dict(tile_elements=tile,K=K,explicit_barrier_sites_per_tile=1,
                          explicit_team_barriers=K,implicit_parallel_join=1,last_tile_elements=tail,
                          last_tile_active_threads=(tail+B-1)//B,
                          nominal_tile_input_B=8*tile,nominal_tile_output_B=8*tile,
                          nominal_tile_IO_B=16*tile,last_tile_IO_B=16*tail,
                          median_ms1=1000*a[1][0],median_ms2=1000*a[2][0],median_msp=1000*a["pooled"][0]))
    assert len(out)==180
    write("tn07_tile_work",out)


def stability():
    rows=read(TABLES/"source_pairs.csv")
    count=Counter()
    for r in rows:
        g=float(r["gap"])>.25
        c=max(float(r["cv1"]),float(r["cv2"]))>.2
        assert truth(r,"gap_over25")==g and truth(r,"cv_any_over20")==c and truth(r,"quality_ok")==(not (g or c))
        count[g,c]+=1
    assert [count[x] for x in ((False,False),(False,True),(True,False),(True,True))]==[772,99,157,43]
    assert len(rows)==1071 and count[True,False]+count[True,True]==200
    write("gap_cv_classes",[dict(Gap_over25=g,CV_any_over20=c,configurations=count[g,c],fraction=count[g,c]/len(rows))
                           for g,c in ((False,False),(False,True),(True,False),(True,True))])


def versions():
    data=[r for r in read(TABLES/"logical_timings.csv") if r["tn"]=="TN05" and r["algo"] in {f"v{i}" for i in range(6)}]
    assert len(data)==162
    write("tn05_versions",data)


if __name__=="__main__":
    ratios=read(TABLES/"matched_ratios.csv")
    stats=pair_audit(ratios)
    tn10(ratios,stats)
    tn07(stats)
    scaling(ratios)
    stability()
    versions()
    (TABLES/"final_review_checks.json").write_text(json.dumps(dict(run_id=RID,verified_baselines=len(ratios),missing_baselines=0,
                      correct_ratio_direction=True,strict_rule_and_bounds_recomputed=True,
                      excluded_wrong_B_self_exports=495,independent_sources=len(stats),blocks=2142,reps=21420,
                      logical_configurations=1423,aliases=352,high_gap=200),indent=2)+"\n",encoding="utf-8")
    print("Final independent audit: 2,229 ratios and constraints, zero missing baselines, all dataset invariants pass.")
