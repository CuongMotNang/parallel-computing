"""Run the frozen stability, profiling and small wait/binding diagnostic grids."""
from dataclasses import asdict
import fcntl
from itertools import product
from pathlib import Path
import random
from statistics import median, quantiles

from run import RUNS, build, command, correctness, create, event, host, measure, stamp
from matrix import Config
from storage import load_results, write_csv, write_json

REPS = 10
SEEDS = (2026120901, 2026120902)


def telemetry():
    group = next(line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines()
                 if line.startswith("0::"))
    root = Path("/sys/fs/cgroup")
    ancestors = [root / group.lstrip("/"), *(root / group.lstrip("/")).parents]
    values = {}
    for path in dict.fromkeys(ancestors):
        if path == root or root in path.parents:
            values[str(path)] = {name: (path / name).read_text().strip()
                                 for name in ("cpu.max", "cpu.stat", "cpuset.cpus.effective")
                                 if (path / name).is_file()}
    return {"utc": stamp(), "cgroups": values, "loadavg": Path("/proc/loadavg").read_text().strip(),
            "cpu_pressure": Path("/proc/pressure/cpu").read_text().strip(),
            "guest_tasks": command(["ps", "-eo", "pcpu,stat,comm", "--sort=-pcpu"]).stdout.splitlines()[:16]}


def execute(root, parent, name, rows, wait=None, seed=None):
    folder = root / name
    (folder / "configs").mkdir(parents=True)
    (folder / "logs").mkdir()
    write_json(folder / "manifest.json", {
        "parent_run": root.name, "reps": parent["reps"], "warmups": 2,
        "omp_wait_policy": wait or "runtime-default", "order_seed": seed,
        "schedule": [c.id for c in rows],
        "configurations": [asdict(c) for c in rows], "before": telemetry(),
    })
    outcomes = {c.id: measure(folder, root / "bin", parent, c, wait_policy=wait) for c in rows}
    results = load_results(folder, rows, parent["reps"])
    write_json(folder / "outcome.json", {"outcomes": outcomes, "after": telemetry()})
    return results


def times(result):
    return [sec for _, sec, _ in result["data"]["times"]]


def compare(rows, blocks):
    for c in rows:
        a, b = (part.get(c.id) for part in blocks)
        if not a or not b:
            yield dict(algo=c.algo, n=c.n, threads=c.threads, block1_s="", block2_s="",
                       relative_gap="", passed=False)
            continue
        first, second = (median(times(item)) for item in (a, b))
        gap = max(first, second) / min(first, second) - 1
        yield dict(algo=c.algo, n=c.n, threads=c.threads, block1_s=first, block2_s=second,
                   relative_gap=gap, passed=gap <= .25)


def main():
    with (RUNS / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = [Config("TN08", "scan", algo, n, p) for algo, n, p in
                product(("copy", "blocked", "blocked_opt", "blelloch"), (2**16, 2**20), (4, 12, 14, 16))]
        identity, hardware = host()
        root, manifest = create("validation", SEEDS[0], 2026, REPS, False, rows, identity, hardware)
        print(f"Validation Run ID {root.name}", flush=True)
        write_json(root / "environment.json", telemetry())
        build_dir = build(root, manifest)
        blocks = []
        for i, seed in enumerate(SEEDS, 1):
            order = rows.copy()
            random.Random(seed).shuffle(order)
            blocks.append(execute(root, manifest, f"stability-{i}", order, seed=seed))
        stability = list(compare(rows, blocks))
        write_csv(root / "stability.csv", stability[0].keys(), stability)

        profile = [(Config("TN05", "ablation", "v5", 2**20, p),
                    Config("TN06", "profile", "blocked_opt_profile", 2**20, p)) for p in (4, 16)]
        both = [execute(root, manifest, f"profiling-{i}",
                        [c for pair in profile for c in (pair if i == 1 else pair[::-1])])
                for i in (1, 2)]
        observations = []
        for i, results in enumerate(both, 1):
            for a, b in profile:
                if a.id not in results or b.id not in results:
                    continue
                base, inst = (times(results[c.id]) for c in (a, b))
                ratios = [y / x - 1 for x, y in zip(base, inst, strict=True)]
                q1, _, q3 = quantiles(ratios, n=4, method="inclusive")
                observations.append(dict(block=i, threads=a.threads, baseline_median_s=median(base),
                                         profile_median_s=median(inst), ratio_of_medians=median(inst)/median(base)-1,
                                         paired_median=median(ratios), paired_q1=q1, paired_q3=q3))
        write_csv(root / "profiling.csv", ("block", "threads", "baseline_median_s", "profile_median_s",
                  "ratio_of_medians", "paired_median", "paired_q1", "paired_q3"), observations)

        diagnosis = []
        for wait in ("ACTIVE", "PASSIVE"):
            configs = [Config("TN09", "scan", "blocked_opt", 2**20, 16, bind=bind)
                       for bind in ("false", "close", "spread")]
            random.Random(SEEDS[0]).shuffle(configs)
            results = execute(root, manifest, wait.lower(), configs, wait, seed=SEEDS[0])
            for c in configs:
                if c.id not in results:
                    continue
                result = results[c.id]
                sample = times(result)
                diagnosis.append(dict(wait=wait, bind=c.bind, min_s=min(sample), median_s=median(sample),
                                      max_s=max(sample), **result["process_context_switches"]))
        write_csv(root / "wait_binding.csv",
                  ("wait", "bind", "min_s", "median_s", "max_s", "voluntary", "involuntary"), diagnosis)
        correctness(root, build_dir, False)
        write_json(root / "validation.json", {"finished_utc": stamp(), "seed_by_stability_block": SEEDS,
                   "stability_pairs_passed": sum(row["passed"] for row in stability), "stability_pairs": len(rows),
                   "profiling_pairs": len(observations), "diagnostic_configs": len(diagnosis)})
        event(root, "validation_finished")
        print(f"{sum(row['passed'] for row in stability)}/{len(rows)} stability pairs passed", flush=True)


if __name__ == "__main__":
    main()
