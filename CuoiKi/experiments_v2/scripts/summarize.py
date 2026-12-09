"""Export isolated CSV tables and plots from accepted configurations."""
from collections import defaultdict
from dataclasses import asdict
from statistics import mean, median, quantiles, stdev

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from storage import write_csv

DIMENSIONS = ("run_id", "config_id", "tn", "kind", "algo", "n", "threads", "block",
              "per_thread", "bind", "places", "retention", "threads_actual", "timing_scope",
              "dataset_seed")
STATS = ("reps", "median_s", "mean_s", "min_s", "max_s", "q1_s", "q3_s", "iqr_s", "stdev_s")
PHASES = ("reduce_s", "offset_s", "local_scan_s", "barrier_s", "thread_elapsed_s")
METRICS = ("elements_per_s", "effective_gb_s", "estimated_array_access_bytes",
           "estimated_array_access_gb_s", "speedup_seq", "efficiency_seq", "speedup_internal",
           "efficiency_internal", "weak_efficiency", "ratio_to_copy", "speedup_vs_unbound",
           "speedup_vs_v0", "relative_time_vs_v5")


def statistics(values):
    q1, _, q3 = quantiles(values, n=4, method="inclusive") if len(values) > 1 else values * 3
    return dict(zip(STATS, (len(values), median(values), mean(values), min(values), max(values),
                            q1, q3, q3 - q1, stdev(values) if len(values) > 1 else None), strict=True))


def estimated_bytes(row):
    n, algo, kept = row["n"], row["algo"], row["kept"]
    if row["kind"] == "compact":
        if algo == "par3":
            return 8 * (6 * n + 3 * kept)
        return 8 * ((2 if algo == "fused" else 1) * n + kept)
    if algo in ("seq", "copy"):
        return 16 * n
    if algo == "hillis_steele":
        levels = (n - 1).bit_length()
        return 16 * n * (1 + levels % 2) + 8 * (3 * n * levels - ((1 << levels) - 1))
    if algo == "blelloch":
        m = 1 << (n - 1).bit_length()
        return 8 * (4 * n + m + 7 * (m - 1))
    if algo == "omp_scan":
        return 32 * n
    return 24 * n


def group(rows, fields):
    groups = defaultdict(list)
    for row in rows:
        groups[tuple(row[field] for field in fields)].append(row)
    return groups


def calculate_metrics(rows):
    baseline = {(row["tn"], row["n"], row["algo"], row["threads"], row["retention"], row["bind"]):
                row["median_s"] for row in rows if row["tn"] != "TN07"}
    weak_one = {(row["algo"], row["per_thread"]): row["median_s"]
                for row in rows if row["tn"] == "TN04" and row["threads"] == 1}
    for row in rows:
        tn, n, algo, p, ratio, bind = (row[key] for key in
                                      ("tn", "n", "algo", "threads", "retention", "bind"))
        t = row["median_s"]
        est = estimated_bytes(row)
        row.update(elements_per_s=n / t, estimated_array_access_bytes=est,
                   estimated_array_access_gb_s=est / t / 1e9)
        if row["kind"] != "compact":
            row["effective_gb_s"] = 16 * n / t / 1e9
        if tn in ("TN02", "TN03", "TN08", "TN10"):
            seq = baseline.get((tn, n, "seq", 1, ratio, bind))
            if seq and algo != "copy":
                row["speedup_seq"] = seq / t
                row["efficiency_seq"] = seq / t / p
        if tn == "TN03":
            internal = baseline.get((tn, n, algo, 1, ratio, bind))
            if internal:
                row["speedup_internal"] = internal / t
                row["efficiency_internal"] = internal / t / p
        if tn == "TN04":
            one = weak_one.get((algo, row["per_thread"]))
            if one:
                row["weak_efficiency"] = one / t
        if tn == "TN08":
            copy = baseline.get((tn, n, "copy", p if algo != "seq" else 1, ratio, bind))
            if copy:
                row["ratio_to_copy"] = copy / t
        if tn == "TN09":
            unbound = baseline.get((tn, n, algo, p, ratio, "false"))
            if unbound:
                row["speedup_vs_unbound"] = unbound / t
        if tn == "TN05":
            v0 = baseline.get((tn, n, "v0", p, ratio, bind))
            v5 = baseline.get((tn, n, "v5", p, ratio, bind))
            if v0:
                row["speedup_vs_v0"] = v0 / t
            if v5:
                row["relative_time_vs_v5"] = t / v5


def save_lines(path, rows, x, y, series, panel=(), logx=False, logy=False):
    rows = [row for row in rows if row.get(y) is not None]
    if not rows:
        return
    panels = sorted(group(rows, panel).items())
    cols = min(3, len(panels))
    height = (len(panels) + cols - 1) // cols
    fig, axes = plt.subplots(height, cols, squeeze=False, figsize=(4.2 * cols, 3.5 * height),
                             layout="constrained")
    for ax, (label, subset) in zip(axes.flat, panels):
        for key, points in sorted(group(subset, series).items()):
            points = sorted(points, key=lambda row: row[x])
            ax.plot([row[x] for row in points], [row[y] for row in points], marker=".",
                    label=" / ".join(map(str, key)))
        ax.set_title(", ".join(f"{name}={value}" for name, value in zip(panel, label)))
        if logx:
            ax.set_xscale("log", base=2)
        if logy:
            ax.set_yscale("log")
        ax.set(xlabel=x, ylabel=y)
        ax.grid(alpha=.25)
        ax.legend(fontsize=7)
    for ax in list(axes.flat)[len(panels):]:
        ax.set_visible(False)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def plot_ablation(path, rows):
    panels = sorted(group(rows, ("n", "threads")).items())
    if not panels:
        return
    cols = min(3, len(panels))
    fig, axes = plt.subplots((len(panels) + cols - 1) // cols, cols, squeeze=False,
                             figsize=(4.1 * cols, 3.6 * ((len(panels) + cols - 1) // cols)),
                             layout="constrained")
    for ax, ((n, p), subset) in zip(axes.flat, panels):
        names = ("v0", "v1", "v2", "v3", "v4", "v5", "blocked_opt", "no_tiling",
                 "no_padding", "no_simd_pragma", "no_private_offsets", "no_double_buffer")
        data = {row["algo"]: row["median_s"] * 1000 for row in subset}
        shown = [name for name in names if name in data]
        ax.barh(shown, [data[name] for name in shown])
        ax.invert_yaxis()
        ax.set(title=f"n={n}, p={p}", xlabel="Median (ms)")
    for ax in list(axes.flat)[len(panels):]:
        ax.set_visible(False)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def export(run, matrix, manifest, results):
    timing, phase, affinity, places, groups, phase_runs, diagnostics = [], [], [], [], [], [], []
    for config in matrix:
        if config.id not in results:
            continue
        result = results[config.id]
        data = result["data"]
        dims = dict(run_id=run.name, config_id=config.id, **asdict(config),
                    threads_actual=data["actual"], timing_scope=config.timing_scope,
                    dataset_seed=manifest["dataset_seed"])
        diagnostics.append(dict(run_id=run.name, config_id=config.id, tn=config.tn,
                                warmup_regions=data["regions"], **data["usage"],
                                process_elapsed_s=result["process_elapsed_s"],
                                memory_floor_bytes=config.array_bytes,
                                available_before_bytes=result["memory_before"]["available"],
                                available_after_bytes=result["memory_after"]["available"]))
        for rep, sec, kept in data["times"]:
            timing.append(dict(**dims, rep=rep, time_s=sec, kept=kept))
        for rep, tid, *samples in data["phases"]:
            phase.append(dict(**dims, rep=rep, tid=tid, **dict(zip(PHASES, samples, strict=True))))
        if config.tn == "TN09":
            ((count, policy),) = data["places_info"]
            if not count:
                places.append(dict(**dims, runtime_policy=policy, count=count, place=-1, cpu_ids=""))
            for place, cpus in data["places"]:
                places.append(dict(**dims, runtime_policy=policy, count=count, place=place, cpu_ids=cpus))
            for tid, place, cpu, ok, cpus in data["affinity"]:
                affinity.append(dict(**dims, tid=tid, place=place, cpu=cpu, mask_ok=ok, mask=cpus))
        groups.append(dict(**dims, kept=data["times"][0][2],
                           **statistics([row[1] for row in data["times"]])))

    write_csv(run / "raw" / "timings.csv", (*DIMENSIONS, "rep", "time_s", "kept"), timing)
    write_csv(run / "raw" / "thread_phases.csv", (*DIMENSIONS, "rep", "tid", *PHASES), phase)
    write_csv(run / "raw" / "affinity.csv", (*DIMENSIONS, "tid", "place", "cpu", "mask_ok", "mask"),
              affinity)
    write_csv(run / "raw" / "places.csv", (*DIMENSIONS, "runtime_policy", "count", "place", "cpu_ids"),
              places)
    write_csv(run / "raw" / "diagnostics.csv",
              ("run_id", "config_id", "tn", "warmup_regions", "peak_rss_kib", "major_faults_timed",
               "minor_faults_timed", "process_elapsed_s", "memory_floor_bytes", "available_before_bytes",
               "available_after_bytes"), diagnostics)
    phase_columns = tuple(f"{field.removesuffix('_s')}_sum_thread_s" for field in PHASES)
    timings = {(row["config_id"], row["rep"]): row["time_s"] for row in timing}
    for (key, rep), rows in group(phase, ("config_id", "rep")).items():
        dims = {field: rows[0][field] for field in DIMENSIONS}
        sums = {col: sum(row[name] for row in rows) for col, name in zip(phase_columns, PHASES)}
        phase_runs.append(dict(**dims, rep=rep, wall_s=timings[key, rep], **sums,
                               max_thread_elapsed_s=max(row["thread_elapsed_s"] for row in rows)))
    write_csv(run / "summary" / "phase_totals.csv",
              (*DIMENSIONS, "rep", "wall_s", *phase_columns, "max_thread_elapsed_s"), phase_runs)
    by_thread = []
    for _, rows in group(phase, ("config_id", "tid")).items():
        dims = {field: rows[0][field] for field in DIMENSIONS}
        for metric in PHASES:
            by_thread.append(dict(**dims, tid=rows[0]["tid"], phase=metric,
                                  **statistics([row[metric] for row in rows])))
    write_csv(run / "summary" / "phase_by_thread.csv",
              (*DIMENSIONS, "tid", "phase", *STATS), by_thread)
    provenance = ()
    if "locked" in manifest:
        from locked import config, projection
        logical, present, _, _ = projection(run, manifest, results)
        measured = {row["config_id"]: row for row in groups}
        groups = [dict(measured[present[row["config_id"]]], **asdict(config(row)),
                       config_id=row["config_id"], measure_id=present[row["config_id"]],
                       action=row["action"], tier=row["request_tier"])
                  for row in logical if row["config_id"] in present]
        provenance = ("measure_id", "action", "tier")
    calculate_metrics(groups)
    write_csv(run / "summary" / "statistics.csv", (*DIMENSIONS, *provenance, "kept", *STATS, *METRICS), groups)

    by_tn = {tn: rows for (tn,), rows in group(groups, ("tn",)).items()}
    crossings = []
    candidates = [row for row in by_tn.get("TN02", []) if row["algo"] != "seq" and "speedup_seq" in row]
    for (algo, p), rows in group(candidates, ("algo", "threads")).items():
        points = sorted(rows, key=lambda row: row["n"])
        index = next((i for i, row in enumerate(points) if row["speedup_seq"] >= 1), None)
        crossings.append(dict(algo=algo, threads=p, first_n=points[index]["n"] if index is not None else None,
                              previous_n=points[index - 1]["n"] if index else None,
                              status="not_observed" if index is None else
                              ("at_lowest_sample" if index == 0 else "bracketed_by_samples")))
    write_csv(run / "summary" / "break_even.csv", ("algo", "threads", "first_n", "previous_n", "status"),
              crossings)
    best = [min(rows, key=lambda row: (row["median_s"], row["block"]))
            for rows in group(by_tn.get("TN07", []), ("n", "threads")).values()]
    write_csv(run / "summary" / "block_best.csv", ("n", "threads", "block", "median_s"),
              [{key: row[key] for key in ("n", "threads", "block", "median_s")} for row in best])

    def plot(tag, name, x, y, series, panel=(), **kwargs):
        save_lines(run / "figures" / f"{tag.lower()}_{name}.png", by_tn.get(tag, []),
                   x, y, series, panel, **kwargs)

    size_rows = by_tn.get("TN02", [])
    copy_rows = [row for row in size_rows if row["algo"] == "copy"]
    scan_rows = [row for row in size_rows if row["algo"] not in ("copy", "seq")]
    size_baselines = [dict(row, threads=p) for row in size_rows if row["algo"] == "seq"
                      for p in sorted({point["threads"] for point in scan_rows})]
    save_lines(run / "figures" / "tn02_time.png", scan_rows + size_baselines, "n", "median_s",
               ("algo",), ("threads",), logx=True, logy=True)
    save_lines(run / "figures" / "tn02_speedup.png", scan_rows + size_baselines, "n", "speedup_seq",
               ("algo",), ("threads",), logx=True)
    save_lines(run / "figures" / "tn02_copy.png", copy_rows, "n", "effective_gb_s",
               ("threads",), logx=True)
    for metric in ("median_s", "speedup_seq", "speedup_internal", "efficiency_seq",
                   "efficiency_internal", "elements_per_s"):
        plot("TN03", metric, "threads", metric, ("algo",), ("n",))
    plot("TN04", "weak_efficiency", "threads", "weak_efficiency", ("algo",), ("per_thread",))
    plot_ablation(run / "figures" / "tn05_ablation.png", by_tn.get("TN05", []))
    phase_alpha = ("wall_s", "max_thread_elapsed_s", *phase_columns[:4])
    phase_plot_rows = [dict(n=n, threads=p, metric=key, seconds=median([row[key] for row in rows]),
                            basis="wall / one thread" if key in phase_alpha[:2] else "sum over threads")
                       for (n, p), rows in group(phase_runs, ("n", "threads")).items() for key in phase_alpha]
    save_lines(run / "figures" / "tn06_phases.png", phase_plot_rows,
               "threads", "seconds", ("metric",), ("n", "basis"))
    plot("TN07", "block", "block", "median_s", ("threads",), ("n",), logx=True)
    plot("TN08", "effective", "threads", "effective_gb_s", ("algo",), ("n",))
    plot("TN09", "binding", "threads", "median_s", ("bind",), ("n", "algo"))
    plot("TN10", "compaction", "threads", "speedup_seq", ("algo",), ("n", "retention"))
