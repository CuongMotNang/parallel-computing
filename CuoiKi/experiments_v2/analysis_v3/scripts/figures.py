"""Publication figures regenerated solely from analysis CSVs."""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

from derive import OUT, TABLES

DEST=OUT/"figures"
DEST.mkdir(exist_ok=True)
TIMES=pd.read_csv(TABLES/"logical_timings.csv")
TIMES["block_id"]=TIMES["block_id"].astype(str)
RT=pd.read_csv(TABLES/"matched_ratios.csv")
COLORS=["#0072b2","#d55e00","#009e73","#8d5794","#a46900","#54636c","#b34477"]
PALETTE={"seq":"#383c41","blocked":"#0072b2","blocked_opt":"#d55e00","omp_scan":"#009e73",
         "blelloch":"#8d5794","hillis_steele":"#a46900","copy":"#53647c","fused":"#007c83","par3":"#b34477"}
MEASUREMENT_STYLE=(("1","-"),("2","--"))
LABELS={"hillis_steele":"Hillis–Steele","blelloch":"Blelloch","blocked":"Blocked","blocked_opt":"Blocked-opt",
        "omp_scan":"omp scan","seq":"Seq","copy":"Copy","par3":"Par3","fused":"Fused"}
plt.rcParams.update({"axes.spines.top":False,"axes.spines.right":False,"axes.grid":True,"grid.alpha":.18,
                     "font.size":9,"figure.dpi":140,"svg.hashsalt":"combined-v3-analysis","pdf.fonttype":42})


def save(fig,name,title):
    fig.suptitle(title,fontsize=13,fontweight="bold")
    fig.savefig(DEST/(name+".png"),dpi=155)
    if not name.startswith("TN06_"):
        fig.savefig(DEST/(name+".pdf"),metadata={"CreationDate":None,"ModDate":None})
    plt.close(fig)


def line_times(ax,frame,x,algorithms,scale=1000,iqr=False):
    for algo in algorithms:
        color=PALETTE.get(algo,"#54636c")
        for b,style in MEASUREMENT_STYLE:
            g=frame[(frame.algo==algo)&(frame.block_id==b)].sort_values(x)
            if g.empty:
                continue
            xv=np.log2(g[x]) if x in ("n","block") else g[x]
            ax.plot(xv,g.median_s*scale,style,color=color,marker="o",markersize=3,
                    label=LABELS.get(algo,algo) if b=="1" else None)
            if iqr:
                ax.fill_between(xv,g.q1_s*scale,g.q3_s*scale,color=color,alpha=.09)


def line_ratios(ax,frame,x,algorithms,metrics=("S1","S2"),multiplier=None):
    for algo in algorithms:
        color=PALETTE[algo]
        g=frame[frame.algo==algo].sort_values(x)
        if g.empty:
            continue
        xx=np.log2(g[x]) if x in ("n","B") else g[x]
        y1,y2=[g[k]*(g[multiplier] if multiplier else 1) for k in metrics]
        ax.plot(xx,y1,"-o",color=color,markersize=3,label=LABELS.get(algo,algo))
        ax.plot(xx,y2,"--",color=color,linewidth=1.1)
        ax.fill_between(xx,y1,y2,color=color,alpha=.09)


algos=["seq","blocked","blocked_opt","omp_scan","blelloch","hillis_steele"]
parallel=[a for a in algos if a!="seq"]

fig,axs=plt.subplots(1,2,figsize=(11,4),layout="constrained",sharey=True)
for ax,p in zip(axs,(4,16)):
    grid=TIMES[(TIMES.tn=="TN02")&((TIMES.threads==p)|(TIMES.algo=="seq"))]
    line_times(ax,grid,"n",algos,iqr=True)
    ax.set(title=f"p={p}, Seq p=1",xlabel="log₂(n)",ylabel="Kernel time (ms)",yscale="log")
axs[0].legend(ncol=2,fontsize=8)
save(fig,"TN02_size","TN02  Size scaling | solid B1, dashed B2, shaded IQR")

fig,axs=plt.subplots(2,2,figsize=(11,6.8),layout="constrained",sharey="row")
for row,metric in enumerate(("seq","self")):
    for col,n in enumerate((2**20,2**26)):
        ax=axs[row,col]
        g=RT[(RT.tn=="TN03")&(RT.metric==metric)&(RT.n==n)]
        line_ratios(ax,g,"p",parallel)
        ax.axhline(1,color="#666666",linewidth=.8)
        if metric=="self":
            ax.plot([1,16],[1,16],":",color="#666666",linewidth=.9,label="Ideal p")
        ax.set(title=f"n=2^{int(math.log2(n))} | {metric} baseline",xlabel="Threads",ylabel="Speedup (×)",yscale="log")
axs[0,0].legend(ncol=2,fontsize=8)
save(fig,"TN03_strong","TN03  Strong scaling | solid B1, dashed B2, shade spans ratios")

fig,axs=plt.subplots(2,3,figsize=(11.7,6.5),layout="constrained",sharey=True)
for i,metric in enumerate(("seq","self")):
    for ax,n in zip(axs[i],(2**20,2**23,2**26)):
        g=RT[(RT.tn=="TN03")&(RT.metric==metric)&(RT.n==n)]
        line_ratios(ax,g,"p",parallel,metrics=("E1","E2"))
        ax.axhline(1,color="#666666",linewidth=.8)
        ax.set(title=f"n=2^{int(math.log2(n))} | {metric} p=1",xlabel="Threads p",ylabel="Efficiency S/p",yscale="log")
axs[0,0].legend(ncol=2,fontsize=7)
save(fig,"TN03_efficiency","TN03  Efficiency | two baselines, block ratio bands")

fig,axs=plt.subplots(2,2,figsize=(10,6.4),layout="constrained",sharey="row")
for col,load in enumerate((2**16,2**20)):
    g=RT[(RT.tn=="TN04")&(RT.per_thread==load)]
    for row in (0,1):
        ax=axs[row,col]
        line_ratios(ax,g,"p",parallel+["copy"],multiplier="p" if row else None)
        if row:
            ax.plot([1,16],[1,16],":",color="#666666",label="Ideal p")
        else:
            ax.axhline(1,color="#666666",linewidth=.8)
        ax.set(title=f"2^{int(math.log2(load))} elements/thread",xlabel="Threads p",
               ylabel="Aggregate throughput / p=1 (×)" if row else "Weak efficiency (×)",yscale="log")
axs[0,0].legend(ncol=2,fontsize=8)
save(fig,"TN04_weak","TN04  Same work per thread | solid B1, dashed B2, ratio bands")

fig,ax=plt.subplots(figsize=(10,4.8),layout="constrained")
features=["drop_tiling","drop_padding","drop_pragma","drop_private_offsets","drop_double_buffer","v5_vs_original"]
ab=RT[RT.metric.isin(features)].copy()
group=[(n,p) for n in (2**20,2**23,2**26) for p in (4,8,16)]
val=np.array([[np.log2(ab[(ab.metric==m)&(ab.n==n)&(ab.p==p)].Sp.iloc[0]) for n,p in group] for m in features])
im=ax.pcolormesh(np.arange(len(group)+1)-.5,np.arange(len(features)+1)-.5,val,cmap="RdBu",vmin=-1.2,vmax=1.2)
ax.invert_yaxis()
for i,metric in enumerate(features):
    for j,(n,p) in enumerate(group):
        r=ab[(ab.metric==metric)&(ab.n==n)&(ab.p==p)].iloc[0]
        mark="*" if r.robust_faster or r.robust_slower else ""
        ax.text(j,i,f"{r.Sp:.2f}{mark}",ha="center",va="center",fontsize=8,
                color="white" if abs(val[i,j])>.75 else "#161616")
ax.set_xticks(range(len(group)),[f"2^{int(math.log2(n))}\np={p}" for n,p in group])
ax.set_yticks(range(len(features)),[m.removeprefix("drop_").replace("_"," ") for m in features])
ax.set(xlabel="Workload and team",ylabel="Feature omitted or original comparator")
ax.grid(False)
colorbar=fig.colorbar(im,ax=ax,label="log₂(T comparator / T V5)")
colorbar.solids.set_rasterized(False)
save(fig,"TN05_ablation","TN05  Pooled gain | * robust two-block difference")

fig,axs=plt.subplots(3,3,figsize=(11,8),layout="constrained",sharey="row")
versions=pd.read_csv(TABLES/"tn05_versions.csv")
versions["block_id"]=versions["block_id"].astype(str)
for ax,(n,p) in zip(axs.flat,group):
    for b,style in MEASUREMENT_STYLE:
        g=versions[(versions.n==n)&(versions.threads==p)&(versions.block_id==b)].sort_values("algo")
        ax.plot(range(6),g.median_s*1000,style,color="#54636c",marker="o",markersize=3)
        ax.fill_between(range(6),g.q1_s*1000,g.q3_s*1000,color="#54636c",alpha=.12)
    ax.set_xticks(range(6),[f"V{i}" for i in range(6)])
    ax.set(title=f"n=2^{int(math.log2(n))}, p={p}",ylabel="Kernel time (ms)",yscale="log")
save(fig,"TN05_evolution","TN05  V0 to V5 | solid B1, dashed B2, shaded IQR")

fig,axs=plt.subplots(2,2,figsize=(9.5,6.4),layout="constrained",sharey="row")
for ax,(n,p) in zip(axs.flat,[(2**20,4),(2**20,16),(2**26,4),(2**26,16)]):
    g=TIMES[(TIMES.tn=="TN07")&(TIMES.n==n)&(TIMES.threads==p)]
    line_times(ax,g,"block",["blocked_opt"],iqr=True)
    ax.axvline(15,color="#545454",linestyle=":",linewidth=1)
    ax.set(title=f"n=2^{int(math.log2(n))}, p={p}",xlabel="log₂(B)",ylabel="Kernel time (ms)",yscale="log")
save(fig,"TN07_block_size","TN07  Algorithm tile B | solid B1, dashed B2, shaded IQR")

fig,axs=plt.subplots(1,3,figsize=(11,3.9),layout="constrained",sharey=True)
tile_work=pd.read_csv(TABLES/"tn07_tile_work.csv")
for ax,n in zip(axs,(2**20,2**23,2**26)):
    for p,marker in ((4,"o"),(16,"s")):
        g=tile_work[(tile_work.n==n)&(tile_work.p==p)].sort_values("K",kind="stable")
        ax.plot(g.K,g.median_ms1,"-",marker=marker,markersize=3,color=PALETTE["blocked_opt"],label=f"p={p}")
        ax.plot(g.K,g.median_ms2,"--",marker=marker,markersize=3,color=PALETTE["blocked_opt"])
    ax.set(title=f"n=2^{int(math.log2(n))}",xlabel="K = explicit team barriers",ylabel="Kernel time (ms)",xscale="log",yscale="log")
axs[0].legend()
save(fig,"TN07_tile_barriers","TN07  Kernel time vs tile count | solid B1, dashed B2")

fig,axs=plt.subplots(1,2,figsize=(10,4.2),layout="constrained",sharey=True)
bw=pd.read_csv(TABLES/"bandwidth.csv")
for ax,p in zip(axs,(4,16)):
    g=bw[(bw.threads==p)]
    for algo in ("copy","blocked","blocked_opt"):
        color=PALETTE[algo]
        for b,style in MEASUREMENT_STYLE:
            q=g[(g.algo==algo)&(g.block_id==b)].sort_values("n")
            ax.plot(np.log2(q.n),q.effective_GB_s,style,color=color,marker="o",label=LABELS[algo] if b=="1" else None,markersize=3)
    ax.set(title=f"p={p}",xlabel="log₂(n)",ylabel="Effective 16n / T (GB/s)")
axs[0].legend()
save(fig,"TN08_copy","TN08  Effective bandwidth | same policy, solid B1, dashed B2")

fig,axs=plt.subplots(1,2,figsize=(10,4),layout="constrained",sharey=True)
for ax,algo in zip(axs,("blocked","blocked_opt")):
    g=RT[(RT.tn=="TN09")&(RT.metric=="bind_false")&(RT.algo==algo)&(RT.n==2**26)]
    for marker,bind in (("s","close"),("o","spread")):
        color=PALETTE[algo]
        q=g[g.bind==bind].sort_values("p")
        ax.plot(q.p,q.S1,"-",marker=marker,color=color,markersize=3,label=bind)
        ax.plot(q.p,q.S2,"--",marker=marker,color=color,markersize=3)
        ax.fill_between(q.p,q.S1,q.S2,color=color,alpha=.1)
    ax.axhline(1,color="#666666",linewidth=.8)
    ax.set(title=LABELS[algo],xlabel="Threads",ylabel="T(false) / T(policy) (×)")
axs[0].legend()
save(fig,"TN09_affinity","TN09  Guest binding at n=2²⁶ | solid B1, dashed B2, ratio bands")

fig,axs=plt.subplots(2,3,figsize=(11.4,6.5),layout="constrained",sharey="row")
for col,n in enumerate((2**20,2**23,2**26)):
    ax=axs[0,col]
    times=TIMES[(TIMES.tn=="TN10")&(TIMES.n==n)&((TIMES.threads==16)|(TIMES.algo=="seq"))]
    line_times(ax,times,"retention",["seq","fused","par3"],iqr=True)
    ax.set(title=f"n=2^{int(math.log2(n))}, p=16",xlabel="Retained input (%)",ylabel="Kernel time (ms)",yscale="log")
    ax=axs[1,col]
    g=RT[(RT.tn=="TN10")&(RT.metric=="compact_seq")&(RT.n==n)&(RT.p==16)]
    line_ratios(ax,g,"retention",["fused","par3"])
    ax.axhline(1,color="#666666",linewidth=.8)
    ax.set(title=f"n=2^{int(math.log2(n))}, p=16",xlabel="Retained input (%)",ylabel="Speedup vs compaction Seq (×)")
axs[0,0].legend()
save(fig,"TN10_compaction","TN10  Time and speedup vs Seq | solid B1, dashed B2, IQR top / ratio bands below")

fig,axs=plt.subplots(1,3,figsize=(12,4),layout="constrained",sharey=True)
grids=pd.read_csv(TABLES/"tn10_fused_par3_grid.csv")
rets=[0,10,25,50,75,100]
ps=[1,2,4,8,12,16]
for ax,n in zip(axs,(2**20,2**23,2**26)):
    data=grids[grids.n==n].set_index(["p","retention"])
    matrix=np.array([[data.loc[(p,r),"Sp"] for r in rets] for p in ps])
    heat=ax.pcolormesh(np.arange(7)-.5,np.arange(7)-.5,matrix,cmap="YlGnBu",vmin=1,vmax=3.4)
    for i,p in enumerate(ps):
        for j,r in enumerate(rets):
            point=data.loc[(p,r)]
            ax.text(j,i,f"{point.Sp:.2f}"+("*" if point.robust_faster else ""),ha="center",va="center",
                    fontsize=8,color="white" if point.Sp>2.55 else "#131820")
    ax.set_xticks(range(6),rets)
    ax.set_yticks(range(6),ps)
    ax.set(title=f"n=2^{int(math.log2(n))}",xlabel="Retained input (%)",ylabel="Threads p")
    ax.grid(False)
axs[0].invert_yaxis()
colorbar=fig.colorbar(heat,ax=axs,label="Pooled T(Par3) / T(Fused) (×)")
colorbar.solids.set_rasterized(False)
save(fig,"TN10_fused_par3_heatmap","TN10  Fused versus Par3 | all 108 coordinates, * robust two-block advantage")

fig,axs=plt.subplots(1,2,figsize=(10.5,4.2),layout="constrained")
sp=pd.read_csv(TABLES/"source_pairs.csv")
g=np.sort(sp.gap*100)
axs[0].step(g,np.arange(1,len(g)+1)/len(g)*100,color=COLORS[0])
axs[0].axvline(25,color=COLORS[1],linestyle="--")
axs[0].set(xlabel="Two-block median Gap (%)",ylabel="Cumulative independent sources (%)")
stability=pd.read_csv(TABLES/"stability_groups.csv")
by=stability[(stability.view=="independent")&(stability.dimension=="tn")]
axs[1].bar(by.value,100*by.high_gap/by.distinct_sources,color=COLORS[0])
for j,r in enumerate(by.itertuples()):
    axs[1].text(j,100*r.high_gap/r.distinct_sources+.65,f"{r.high_gap}/{r.distinct_sources}",ha="center",fontsize=8)
axs[1].set(xlabel="Source TN",ylabel="Gap >25% (%)",ylim=(0,33))
save(fig,"stability","V3  Block variability | 1,071 independent sources")

fig,ax=plt.subplots(figsize=(9,4.2),layout="constrained")
noise=pd.read_csv(TABLES/"tn06_noise01.csv")
for i,(n,p) in enumerate([(2**20,4),(2**20,16),(2**23,4),(2**23,16)]):
    q=noise[(noise.n==n)&(noise.p==p)]
    ax.scatter(np.arange(len(q))+(i-1.5)*.16,100*q.p90_abs,color=COLORS[i],label=f"2^{int(math.log2(n))}, p={p}")
ax.set_xticks(range(5),["D0","D1","D2","D3","D4"])
ax.axhline(5,color="#555555",linestyle="--",label="Required ≤5% (D2–D4)")
ax.set(xlabel="A/A design",ylabel="P90 of |B/A − 1| (%)")
ax.legend(ncol=3)
save(fig,"TN06_noise","TN06  Noise Study | session 1 only, early stop")
