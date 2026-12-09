"""Derive V3 tables from accepted raw timings. No benchmark invocation."""
from collections import Counter, defaultdict
from itertools import combinations
import csv
import json
import math
from pathlib import Path
import statistics as st

OUT=Path(__file__).resolve().parents[1]
BASE=OUT.parent
RID="20261209T021743Z-v3-combined-c26893a2"
RUN=BASE/"runs"/RID
TABLES=OUT/"tables"
B0=32768


def read(path):
    with path.open(newline="",encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream,strict=True))


def write(name, rows, fields=None):
    if not rows and fields is None:
        raise ValueError(f"Empty output: {name}")
    TABLES.mkdir(exist_ok=True)
    with (TABLES/f"{name}.csv").open("w",newline="",encoding="utf-8") as stream:
        fields=fields or list(dict.fromkeys(k for row in rows for k in row))
        writer=csv.DictWriter(stream,fields)
        writer.writeheader()
        writer.writerows(rows)


def stats(xs):
    q1,_,q3=st.quantiles(xs,n=4,method="inclusive")
    mean=st.mean(xs)
    sd=st.stdev(xs)
    return dict(samples=len(xs),median_s=st.median(xs),mean_s=mean,sd_s=sd,cv=sd/mean,
                q1_s=q1,q3_s=q3,iqr_s=q3-q1,min_s=min(xs),max_s=max(xs),
                near_8ms=sum(abs(x-.008)<=.00015 for x in xs),near_16ms=sum(abs(x-.016)<=.00015 for x in xs))


def execution_key(r):
    algo={"v0":"blocked","no_double_buffer":"v4"}.get(r["algo"],r["algo"])
    kind="scan" if r["algo"]=="v0" else r["kind"]
    block=r["block"] if (kind!="scan" or algo=="blocked_opt") else 0
    return (kind,algo,r["n"],r["threads"],block,r["bind"],r["places"],r["wait_policy"],r["retention"],
            r["dataset_seed"],r["timing_scope"],r["affinity_probe"])


class Study:
    def __init__(self):
        matrix=read(RUN/"protocol/FINAL_EXPERIMENT_MATRIX_V3.csv")
        int_fields=("n","threads","block","per_thread","retention","dataset_seed","affinity_probe")
        matrix=[r|{k:int(r[k]) for k in int_fields} for r in matrix]
        self.all={r["config_id"]:r for r in matrix}
        assert len(matrix)==len(self.all)==1438
        self.sources={r["measure_id"]:r for r in matrix if r["action"]=="measure" and r["tn"]!="TN06"}
        all_sources=[r for r in matrix if r["action"]=="measure"]
        assert len({execution_key(r) for r in all_sources})==len(all_sources)==1086
        assert len(self.sources)==1071
        for r in matrix:
            source=self.all[r["measure_id"]]
            assert source["action"]=="measure" and execution_key(r)==execution_key(source)
        self.logical=[r for r in matrix if r["tn"]!="TN06"]
        assert len(self.logical)==1423 and sum(r["action"]=="reuse" for r in self.logical)==352
        raw=read(RUN/"summary/raw.csv")
        self.raw=raw
        self.samples=defaultdict(list)
        for r in raw:
            assert r["run_id"]==RID and r["measure_id"] in self.sources
            mid,block,rep=r["measure_id"],int(r["block_id"]),int(r["rep_in_block"])
            t=float(r["time_s"])
            assert math.isfinite(t) and t>0 and block in (1,2)
            source=self.sources[mid]
            assert int(r["kept"])==(source["n"]*source["retention"]//100 if source["kind"]=="compact" else 0)
            self.samples[mid,block].append((rep,t,r["attempt_id"]))
        assert len(raw)==21420 and len(self.samples)==2142
        self.stat={}
        self.pairs={}
        self.attempt={}
        for mid in self.sources:
            series=[]
            for b in (1,2):
                rows=sorted(self.samples[mid,b])
                assert [r[0] for r in rows]==list(range(10)) and len({r[2] for r in rows})==1
                self.attempt[mid,b]=rows[0][2]
                xs=[r[1] for r in rows]
                self.stat[mid,b]=stats(xs)
                series.extend(xs)
            self.stat[mid,"pooled"]=stats(series)
            a,z=[self.stat[mid,b]["median_s"] for b in (1,2)]
            gap=max(a,z)/min(a,z)-1
            cv1,cv2,cvp=[self.stat[mid,b]["cv"] for b in (1,2,"pooled")]
            self.pairs[mid]=dict(median1_s=a,median2_s=z,median_pooled_s=self.stat[mid,"pooled"]["median_s"],
                                 gap=gap,signed_drift=z/a-1,cv1=cv1,cv2=cv2,cv_pooled=cvp,
                                 gap_over25=gap>.25,cv_any_over20=max(cv1,cv2)>.2,quality_ok=gap<=.25 and max(cv1,cv2)<=.2)
        assert sum(r["gap_over25"] for r in self.pairs.values())==200
        # Recompute all descriptive quantities independently, including pooled order statistics.
        for r in read(RUN/"summary/statistics.csv"):
            block=r["block_id"] if r["block_id"]=="pooled" else int(r["block_id"])
            s=self.stat[r["measure_id"],block]
            for k,v in s.items():
                assert math.isclose(float(r[k]),v,rel_tol=2e-12,abs_tol=1e-15),(k,r)
        self.by_coord={(r["tn"],r["algo"],r["n"],r["threads"],r["block"],r["retention"],r["bind"]):r
                       for r in self.logical}
        assert len(self.by_coord)==len(self.logical)

    def get(self, r, **change):
        d=r|change
        return self.by_coord.get(tuple(d[k] for k in ("tn","algo","n","threads","block","retention","bind")))

    def time(self, r, block):
        return self.stat[r["measure_id"],block]["median_s"]

    def sig(self, r, z):
        return all(self.pairs[c["measure_id"]]["quality_ok"] for c in (r,z))

    def faster(self, r, z):
        if not self.sig(r,z):
            return False
        if max(self.time(r,b) for b in (1,2))>=min(self.time(z,b) for b in (1,2)):
            return False
        return all(self.stat[r["measure_id"],b]["q3_s"] < self.stat[z["measure_id"],b]["q1_s"] for b in (1,2))

    def ratio(self, r, z, metric):
        result=dict(run_id=RID,tn=r["tn"],metric=metric,config_id=r["config_id"],measure_id=r["measure_id"],
                    baseline_config_id=z["config_id"],baseline_measure_id=z["measure_id"],algo=r["algo"],baseline_algo=z["algo"],
                    n=r["n"],baseline_n=z["n"],p=r["threads"],baseline_p=z["threads"],B=r["block"],baseline_B=z["block"],
                    per_thread=r["per_thread"],bind=r["bind"],baseline_bind=z["bind"],retention=r["retention"],
                    scope=r["timing_scope"],baseline_scope=z["timing_scope"],same_source=r["measure_id"]==z["measure_id"])
        speed=[self.time(z,b)/self.time(r,b) for b in (1,2,"pooled")]
        result.update(S1=speed[0],S2=speed[1],Sp=speed[2],ratio_gap=max(speed[:2])/min(speed[:2])-1,
                      signed_ratio_drift=speed[1]/speed[0]-1,ratio_lo=min(self.time(z,b) for b in (1,2))/max(self.time(r,b) for b in (1,2)),
                      ratio_hi=max(self.time(z,b) for b in (1,2))/min(self.time(r,b) for b in (1,2)),
                      faster_both=min(speed[:2])>1,slower_both=max(speed[:2])<1,sign_flip=(speed[0]-1)*(speed[1]-1)<0,
                      robust_faster=self.faster(r,z),robust_slower=self.faster(z,r),
                      both_gap_ok=all(not self.pairs[c["measure_id"]]["gap_over25"] for c in (r,z)),
                      both_quality_ok=self.sig(r,z),target_attempt1=self.attempt[r["measure_id"],1],target_attempt2=self.attempt[r["measure_id"],2],
                      baseline_attempt1=self.attempt[z["measure_id"],1],baseline_attempt2=self.attempt[z["measure_id"],2])
        if metric in ("seq","self","compact_seq","compact_self"):
            for b,s in zip((1,2,"p"),speed):
                result[f"E{b}"]=s/r["threads"]
        if metric in ("self","compact_self"):
            p=r["threads"]
            for b,block,s in zip((1,2,"p"),(1,2,"pooled"),speed):
                result[f"overhead{b}_allocated_s"]=p*self.time(r,block)-self.time(z,block)
                if p>1:
                    result[f"effective_serial{b}"]=(1/s-1/p)/(1-1/p)
        return result

    def comparisons(self):
        comparisons=[]
        missing=[]

        def add(r,z,metric,reason="baseline_not_in_TN_grid"):
            if z:
                comparisons.append(self.ratio(r,z,metric))
            else:
                missing.append(dict(tn=r["tn"],config_id=r["config_id"],measure_id=r["measure_id"],metric=metric,reason=reason))

        ablations={
            "v1":("v0","step_v1_tiling"),"v2":("v1","step_v2_padding"),"v3":("v2","step_v3_pragma"),
            "v4":("v3","step_v4_private_offsets"),"v5":("v4","step_v5_double_buffer"),
        }
        leave_one={"no_tiling":"tiling","no_padding":"padding","no_simd_pragma":"pragma",
                   "no_private_offsets":"private_offsets","no_double_buffer":"double_buffer"}
        for r in self.logical:
            tn=r["tn"]
            algo=r["algo"]
            if tn in ("TN02","TN03") and algo!="copy":
                add(r,self.get(r,algo="seq",threads=1),"seq")
                add(r,self.get(r,threads=1),"self")
            elif tn=="TN04":
                add(r,self.get(r,n=r["per_thread"],threads=1),"weak")
            elif tn=="TN05":
                if algo in ablations:
                    base,metric=ablations[algo]
                    add(r,self.get(r,algo=base),metric)
                if algo=="v5":
                    add(r,self.get(r,algo="blocked_opt"),"v5_vs_original")
                    add(r,self.get(r,algo="v0"),"v5_vs_v0")
                    for variant,feature in leave_one.items():
                        add(r,self.get(r,algo=variant),"drop_"+feature)
            elif tn=="TN07":
                add(r,self.get(r,block=B0),"default_B")
            elif tn=="TN08" and algo!="copy":
                add(r,self.get(r,algo="copy"),"copy","no_copy_at_same_n_p")
            elif tn=="TN09" and r["bind"]!="false":
                add(r,self.get(r,bind="false"),"bind_false")
                if r["bind"]=="spread":
                    add(r,self.get(r,bind="close"),"bind_close")
            elif tn=="TN10" and algo!="seq":
                add(r,self.get(r,algo="seq",threads=1),"compact_seq")
                add(r,self.get(r,threads=1),"compact_self")
                if algo=="fused":
                    add(r,self.get(r,algo="par3"),"fused_vs_par3")
        return comparisons,missing


def dims(r):
    return {k:r[k] for k in ("tn","config_id","measure_id","kind","algo","n","threads","block","per_thread","bind","retention","timing_scope","action")}


def descriptive(s):
    write("coverage_by_TN",[dict(tn=tn,logical=len(rows),own_sources=sum(r["action"]=="measure" for r in rows),
                                alias_rows=sum(r["action"]=="reuse" for r in rows),distinct_sources=len({r["measure_id"] for r in rows}),
                                gap_over25_logical=sum(s.pairs[r["measure_id"]]["gap_over25"] for r in rows),
                                gap_over25_own=sum(s.pairs[r["measure_id"]]["gap_over25"] and r["action"]=="measure" for r in rows))
                           for tn in sorted({r["tn"] for r in s.logical}) for rows in ([r for r in s.logical if r["tn"]==tn],)])
    write("alias_map",[dims(r)|dict(source_tn=s.all[r["measure_id"]]["tn"],source_algo=s.all[r["measure_id"]]["algo"],
                                  scope="combined" if r["tn"]!="TN06" else "outside_combined",
                                  execution_key=json.dumps(execution_key(r)),equal_key=execution_key(r)==execution_key(s.all[r["measure_id"]]))
                       for r in s.all.values()])
    write("source_pairs",[dims(r)|s.pairs[mid]|dict(attempt1=s.attempt[mid,1],attempt2=s.attempt[mid,2])
                          for mid,r in s.sources.items()])
    stats_rows=[]
    for r in s.logical:
        mid=r["measure_id"]
        for b in (1,2,"pooled"):
            q=s.stat[mid,b]
            stats_rows.append(dims(r)|dict(run_id=RID,block_id=b,attempt1=s.attempt[mid,1],attempt2=s.attempt[mid,2],
                                           elements_per_s=r["n"]/q["median_s"],
                                           effective_16n_GB_s=16*r["n"]/q["median_s"]/1e9 if r["kind"]=="scan" else "",
                                           kept=r["n"]*r["retention"]//100 if r["kind"]=="compact" else "",**q,**s.pairs[mid]))
    write("logical_timings",stats_rows)


def quality(s, ratios):
    distributions=[]
    for view,configs in (("independent",list(s.sources.values())),("logical_by_TN",s.logical)):
        for dimension in ("tn","n","threads","block","algo","bind"):
            groups=defaultdict(dict)
            for row in configs:
                groups[row[dimension]][row["measure_id"]]=s.pairs[row["measure_id"]]
            for key,group in sorted(groups.items()):
                values=list(group.values())
                gaps=[x["gap"] for x in values]
                distributions.append(dict(view=view,dimension=dimension,value=key,distinct_sources=len(values),
                                          high_gap=sum(x["gap_over25"] for x in values),
                                          high_cv=sum(x["cv_any_over20"] for x in values),quality_ok=sum(x["quality_ok"] for x in values),
                                          median_gap=st.median(gaps),p90_gap=sorted(gaps)[math.ceil(.90*len(gaps))-1],max_gap=max(gaps),
                                          median_cv1=st.median(x["cv1"] for x in values),median_cv2=st.median(x["cv2"] for x in values)))
    write("stability_groups",distributions)
    grouped=defaultdict(list)
    for r in ratios:
        if not r["same_source"]:
            grouped[r["tn"],r["metric"],r["algo"]].append(r)
    sensitivity=[]
    for (tn,metric,algo),items in sorted(grouped.items()):
        for scope in ("all","gap_le_25","gap_and_cv"):
            rs=[r for r in items if scope=="all" or r["both_gap_ok"] and (scope=="gap_le_25" or r["both_quality_ok"])]
            assert len({(r["measure_id"],r["baseline_measure_id"]) for r in rs})==len(rs)
            sensitivity.append(dict(tn=tn,metric=metric,algo=algo,scope=scope,N=len(rs),grid_N=len(items),
                                    S1_median=st.median(r["S1"] for r in rs) if rs else "",
                                    S2_median=st.median(r["S2"] for r in rs) if rs else "",
                                    Sp_median=st.median(r["Sp"] for r in rs) if rs else "",
                                    both_faster=sum(r["faster_both"] for r in rs),both_slower=sum(r["slower_both"] for r in rs),
                                    robust_faster=sum(r["robust_faster"] for r in rs),robust_slower=sum(r["robust_slower"] for r in rs),
                                    rank_flips=sum(r["sign_flip"] for r in rs),
                                    below_one_blocks=sum(r[k]<1 for r in rs for k in ("S1","S2")),
                                    superlinear_self_blocks=sum(r[k]>r["p"] for r in rs for k in ("S1","S2"))
                                    if metric in ("self","compact_self") else "",
                                    ratio_gap_over25=sum(r["ratio_gap"]>.25 for r in rs)))
    write("sensitivity",sensitivity)


def rank(s):
    groups=defaultdict(list)
    for r in s.logical:
        if r["tn"] in ("TN02","TN03") and r["algo"] not in ("seq","copy"):
            groups[r["tn"],r["n"],r["threads"],-1].append(r)
        if r["tn"]=="TN10" and r["algo"]!="seq":
            groups["TN10",r["n"],r["threads"],r["retention"]].append(r)
    matches=[]
    points=[]
    sensitivity=[]
    for (tn,n,p,retention),rs in sorted(groups.items()):
        if len(rs)<2:
            continue
        order=[sorted(rs,key=lambda r:(s.time(r,b),r["algo"])) for b in (1,2)]
        for a,z in combinations(rs,2):
            matches.append(s.ratio(a,z,"rank_same_n_p"))
        local=[(a,z) for a,z in combinations(rs,2) if (s.time(a,1)-s.time(z,1))*(s.time(a,2)-s.time(z,2))<0]
        points.append(dict(tn=tn,n=n,p=p,retention=retention,algorithms=len(rs),rank1=" > ".join(r["algo"] for r in order[0]),
                           rank2=" > ".join(r["algo"] for r in order[1]),winner1=order[0][0]["algo"],winner2=order[1][0]["algo"],
                           flips=len(local),pairs=len(rs)*(len(rs)-1)//2,
                           robust_leader=order[0][0]["algo"] if all(s.faster(order[0][0],z) for z in rs if z!=order[0][0]) else ""))
        for scope,pool in (("all",rs),("gap_le_25",[r for r in rs if not s.pairs[r["measure_id"]]["gap_over25"]]),
                           ("gap_and_cv",[r for r in rs if s.pairs[r["measure_id"]]["quality_ok"]])):
            winners=[min(pool,key=lambda r:(s.time(r,b),r["algo"]))["algo"] for b in (1,2)] if len(pool)>=2 else ["",""]
            sensitivity.append(dict(tn=tn,n=n,p=p,retention=retention,scope=scope,original_algorithms=len(rs),
                                    available_algorithms=len(pool),rankable=len(pool)>=2,winner1=winners[0],winner2=winners[1],
                                    winner_flipped=winners[0]!=winners[1],
                                    original_winner_removed=any(r["algo"] not in {z["algo"] for z in pool} for r in (order[0][0],order[1][0]))))
    write("ranking_groups",points)
    write("ranking_pairs",matches)
    write("ranking_sensitivity",sensitivity)


def curves(s,ratios):
    compare={}
    for r in ratios:
        compare[r["tn"],r["metric"],r["config_id"]]=r
    fits=[]
    increments=[]
    plateaus=[]
    for (n,algo),rs in sorted(group_rows([r for r in s.logical if r["tn"]=="TN03" and r["algo"]!="seq"],"n","algo").items()):
        rs=sorted(rs,key=lambda r:r["threads"])
        b0=next(r for r in rs if r["threads"]==1)
        increments.extend(s.ratio(r,z,"next_tested_p") for z,r in zip(rs,rs[1:]))
        both=[r for r in rs if all(s.time(r,b)<=1.05*min(s.time(z,b) for z in rs) for b in (1,2))]
        plateaus.append(dict(n=n,algo=algo,first_p_near_best_both=min(r["threads"] for r in both) if both else "",
                             within5_both="|".join(str(r["threads"]) for r in both),
                             meaning="Within 5% of both block minima, descriptive only"))
        for b in (1,2):
            v=s.time(b0,b)
            xs=[1-1/r["threads"] for r in rs]
            ys=[s.time(r,b)/v-1/r["threads"] for r in rs]
            unbounded=sum(x*y for x,y in zip(xs,ys))/sum(x*x for x in xs)
            serial=min(1,max(0,unbounded))
            rmse=math.sqrt(st.mean((y-serial*x)**2 for x,y in zip(xs,ys)))
            winner=min(rs,key=lambda r:s.time(r,b))
            near=[r["threads"] for r in rs if s.time(r,b) <= 1.05*s.time(winner,b)]
            fits.append(dict(n=n,algo=algo,block_id=b,baseline_measure_id=b0["measure_id"],fitted_serial=serial,
                             unconstrained_serial=unbounded,rmse_Tp_over_T1=rmse,best_p=winner["threads"],best_measure_id=winner["measure_id"],
                             best_s=s.time(winner,b),first_within5_p=min(near),within5_ps="|".join(map(str,near))))
    write("amdahl_and_saturation",fits)
    write("scaling_increments",increments)
    write("scaling_plateau",plateaus)
    weak=[]
    for (algo,load),rs in sorted(group_rows([r for r in s.logical if r["tn"]=="TN04"],"algo","per_thread").items()):
        for r in sorted(rs,key=lambda r:r["threads"]):
            ratio=compare["TN04","weak",r["config_id"]]
            weak.append(ratio|dict(ideal_per_thread_s1=s.time(r,1),ideal_per_thread_s2=s.time(r,2),
                                   aggregate_scaling1=r["threads"]*ratio["S1"],aggregate_scaling2=r["threads"]*ratio["S2"]))
    write("weak_scaling",weak)
    bchoice=[]
    for (n,p),rs in sorted(group_rows([r for r in s.logical if r["tn"]=="TN07"],"n","threads").items()):
        w1,w2,wp=[min(rs,key=lambda r:s.time(r,b)) for b in (1,2,"pooled")]
        for r in sorted(rs,key=lambda r:r["block"]):
            dominators=[z["block"] for z in rs if z!=r and s.faster(z,r)]
            bchoice.append(compare["TN07","default_B",r["config_id"]]|dict(best1_B=w1["block"],best2_B=w2["block"],bestp_B=wp["block"],
                               B_excluded_by_robust_test=bool(dominators),dominating_B="|".join(map(str,sorted(dominators)))))
    write("block_choice",bchoice)
    crossing=[]
    seq_ratios=[r for r in ratios if r["metric"]=="seq" and r["tn"]=="TN02" and r["algo"]!="seq"]
    for (algo,p),rs in sorted(group_rows(seq_ratios,"algo","p").items()):
        rs.sort(key=lambda r:r["n"])
        valid=[r["n"] for r in rs if r["robust_faster"]]
        crossing.append(dict(algo=algo,p=p,settings=len(rs),confirmed_win_count=len(valid),confirmed_loss_count=sum(r["robust_slower"] for r in rs),
                             flips=sum(r["sign_flip"] for r in rs),first_confirmed_n=min(valid) if valid else "",
                             confirmed_n="|".join(map(str,valid)),last_n=rs[-1]["n"],largest_n_robust_win=rs[-1]["robust_faster"]))
    write("size_crossover",crossing)
    bw=[]
    for r in s.logical:
        if r["tn"]!="TN08":
            continue
        for b in (1,2,"pooled"):
            t=s.time(r,b)
            modeled=24 if r["algo"] in ("blocked","blocked_opt") else 16
            bw.append(dims(r)|dict(block_id=b,median_s=t,effective_GB_s=16*r["n"]/t/1e9,
                                   logical_byte_model_per_elem=modeled,logical_model_GB_s=modeled*r["n"]/t/1e9,
                                   copy_fraction=compare["TN08","copy",r["config_id"]][{1:"S1",2:"S2","pooled":"Sp"}[b]]
                                   if ("TN08","copy",r["config_id"]) in compare else (1 if r["algo"]=="copy" else "")))
    write("bandwidth",bw)


def group_rows(rows,*keys):
    out=defaultdict(list)
    for r in rows:
        out[tuple(r[k] for k in keys)].append(r)
    return out


def baseline_audit(s,ratios):
    # Identify the scope of legacy self ratios at non-default B and named analysis baselines.
    legacy={(r["config_id"],r["block_id"]):r for r in read(RUN/"summary/logical_statistics.csv")}
    output=[]
    for (key,block),r in legacy.items():
        req=s.all[key]
        if req["tn"]=="TN07" and req["block"]!=B0 and r["speedup_self"]:
            output.append(dict(config_id=key,measure_id=req["measure_id"],block_id=block,tn="TN07",metric="self",
                               exported_value=r["speedup_self"],action="do_not_use",reason="p=1 baseline lacks same nondefault B"))
    write("legacy_baseline_exceptions",output)
    spec=[]
    for (tn,metric),rs in sorted(group_rows(ratios,"tn","metric").items()):
        spec.append(dict(tn=tn,metric=metric,rows=len(rs),same_source=sum(r["same_source"] for r in rs),
                         scope_diff=sum(r["scope"]!=r["baseline_scope"] for r in rs),
                         distinct_paired_source_ids=len({(r["measure_id"],r["baseline_measure_id"]) for r in rs})))
    write("baseline_coverage",spec)


def main():
    s=Study()
    descriptive(s)
    ratios,missing=s.comparisons()
    write("matched_ratios",ratios)
    write("missing_baselines",missing,["tn","config_id","measure_id","metric","reason"])
    quality(s,ratios)
    rank(s)
    curves(s,ratios)
    baseline_audit(s,ratios)
    print(f"{len(s.sources)} sources, {len(s.logical)} logical, {len(ratios)} matched comparisons")


if __name__=="__main__":
    main()
