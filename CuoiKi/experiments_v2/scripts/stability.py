"""Survey policies, then independently confirm the winner under the frozen rule."""
import fcntl
from contextlib import contextmanager
from itertools import product
import json
import os
from pathlib import Path
import random
from statistics import mean, median, quantiles, stdev
import subprocess
from threading import Event, Thread
from time import monotonic, perf_counter_ns, sleep, thread_time

from run import FLAGS, ROOT, RUNS, build, command, create, event, host, openmp_env, stamp
from matrix import Config
from storage import digest, memory, read_json, write_csv, write_json
from validate_environment import execute, telemetry, times

RULES = ROOT / "protocol" / "stability_v2.json"


def rows(rules, sizes, threads, policy):
    return [Config("TN09", "scan", algo, n, p, bind=policy[2], places=rules["places"])
            for algo, n, p in product(rules["kernels"], sizes, threads)]


def shuffled(items, seed):
    order = list(items)
    random.Random(seed).shuffle(order)
    return order


def guest_snapshot():
    values = telemetry()
    values.update(memory=memory(), libgomp_package=command(["dpkg-query", "-W", "libgomp1"],
                  check=False).stdout.strip(), ambient_openmp={k: v for k, v in os.environ.items()
                  if k.startswith(("OMP_", "GOMP_"))}, effective_default={k: v for k, v in
                  openmp_env(1).items() if k.startswith(("OMP_", "GOMP_"))})
    candidates = [*Path("/sys/class/thermal").glob("thermal_zone*/temp"),
                  *Path("/sys/devices/system/cpu/cpufreq").glob("policy*/scaling_cur_freq")]
    values["telemetry_candidates_milli"] = {str(p): p.read_text().strip() for p in candidates
                                             if os.access(p, os.R_OK)}
    return values


@contextmanager
def sampling(root):
    stop = Event()
    durations, usage = [], []

    def guest_sample():
        start = thread_time()
        with (root / "guest-load.jsonl").open("x", encoding="utf-8", buffering=1) as log:
            while True:
                t0 = perf_counter_ns()
                cpu = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
                load = Path("/proc/loadavg").read_text().strip()
                log.write(json.dumps({"utc": stamp(), "cpu_jiffies": list(map(int, cpu)),
                                      "loadavg": load}) + "\n")
                durations.append((perf_counter_ns() - t0) / 1000)
                if stop.wait(.5):
                    break
        usage.append(thread_time() - start)

    process = None
    with (root / "windows-sampler.log").open("xb") as log:
        try:
            script = command(["wslpath", "-w", str(ROOT / "scripts" / "sample_windows.ps1")]).stdout.strip()
            output = command(["wslpath", "-w", str(root)]).stdout.strip()
            process = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive",
                                        "-ExecutionPolicy", "Bypass", "-File", script, output],
                                       stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            deadline = monotonic() + 12
            while not (root / "windows-load.csv").exists() and process.poll() is None and monotonic() < deadline:
                sleep(.1)
        except (OSError, subprocess.SubprocessError) as exc:
            log.write(f"{exc}\n".encode())
        guest = Thread(target=guest_sample)
        guest.start()
        try:
            sleep(.8)
            yield
        finally:
            sleep(.8)
            stop.set()
            guest.join()
            (root / "telemetry-stop").touch()
            if process is not None:
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=5)
            write_json(root / "telemetry-overhead.json", {
                "guest_count": len(durations), "guest_sampler_thread_cpu_s": usage[0] if usage else None,
                "guest_wall_us_median": median(durations) if durations else None,
                "guest_wall_us_max": max(durations) if durations else None,
                "windows_exit": process.returncode if process is not None else None,
                "method": "sampler CPU and per-read wall cost; no paired kernel-on/off test",
            })


def comparisons(grid, blocks, limit):
    output = []
    for c in grid:
        a, b = (median(times(block[c.id])) if c.id in block else None for block in blocks)
        gap = max(a, b) / min(a, b) - 1 if a is not None and b is not None else None
        output.append(dict(algo=c.algo, n=c.n, threads=c.threads,
                           block1_s=a, block2_s=b, gap=gap, passed=gap is not None and gap <= limit))
    return output


def block_statistics(grid, accepted, policy, block, window):
    for c in grid:
        dims = dict(policy=policy, block=block, algo=c.algo, n=c.n, threads=c.threads,
                    accepted=c.id in accepted)
        if c.id not in accepted:
            yield dims
            continue
        result = accepted[c.id]
        sample = times(result)
        q1, _, q3 = quantiles(sample, n=4, method="inclusive")
        yield dict(**dims, reps=len(sample), median_s=median(sample),
                   cv=stdev(sample) / mean(sample), iqr_s=q3 - q1,
                   near_8ms=sum(abs(s - .008) <= window for s in sample),
                   near_16ms=sum(abs(s - .016) <= window for s in sample),
                   **result["process_context_switches"], actual=result["data"]["actual"],
                   peak_rss_kib=result["data"]["usage"]["peak_rss_kib"],
                   major_faults=result["data"]["usage"]["major_faults_timed"])


def main():
    rules = read_json(RULES)
    policies = rules["policies"]
    identity, hardware = host()
    with (RUNS / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        root, manifest = create("stability-v2", rules["survey_order_seeds"][0], rules["dataset_seed"],
                                rules["survey_reps"], False,
                                rows(rules, rules["short_sizes"], rules["survey_threads"], policies[0]),
                                identity, hardware)
        print(f"Stability Run ID {root.name}", flush=True)
        write_json(root / "selection-lock.json", {
            "protocol_sha256": digest(RULES), "rank": ["eligible", "passed desc", "p90 asc",
                                                     "median asc", "protocol order"],
            "flags": FLAGS, "protocol": rules,
        })
        write_json(root / "environment-before.json", guest_snapshot())
        build(root, manifest)
        observed = {p[0]: [] for p in policies}
        metrics, order_by_block = [], []
        with sampling(root):
            for block, seed in enumerate(rules["survey_order_seeds"], 1):
                order = shuffled(policies, seed)
                order_by_block.append([p[0] for p in order])
                for policy in order:
                    tag, wait, _ = policy
                    grid = rows(rules, rules["short_sizes"], rules["survey_threads"], policy)
                    accepted = execute(root, manifest, f"survey-{block}-{tag}", shuffled(grid, seed), wait, seed)
                    observed[tag].append(accepted)
                    metrics.extend(block_statistics(grid, accepted, tag, block, rules["anomaly_window_s"]))
            write_csv(root / "survey-statistics.csv", tuple(dict.fromkeys(k for m in metrics for k in m)), metrics)
            pairs, ranking = [], []
            for policy in policies:
                tag = policy[0]
                grid = rows(rules, rules["short_sizes"], rules["survey_threads"], policy)
                details = comparisons(grid, observed[tag], rules["max_gap"])
                pairs.extend(dict(policy=tag, **d) for d in details)
                gaps = [d["gap"] for d in details if d["gap"] is not None]
                ranking.append(dict(policy=tag, eligible=len(gaps) == len(grid), pairs=len(grid),
                                    passed=sum(d["passed"] for d in details),
                                    median_gap=median(gaps) if gaps else None,
                                    p90_gap=(quantiles(gaps, n=10, method="inclusive")[8] if len(gaps) > 1 else
                                             gaps[0] if gaps else None)))
            write_csv(root / "survey-pairs.csv", pairs[0].keys(), pairs)
            eligible = sorted((r for r in ranking if r["eligible"]),
                              key=lambda r: (-r["passed"], r["p90_gap"], r["median_gap"]))
            selected = next((p for p in policies if eligible and p[0] == eligible[0]["policy"]), None)
            write_json(root / "selection.json", {"ranking_in_protocol_order": ranking,
                       "survey_policy_order": order_by_block, "selected": selected})
            if selected:
                confirm(root, manifest, rules, selected)
            else:
                write_json(root / "decision.json", {"status": "NO-GO", "reason": "no eligible survey policy"})
        write_json(root / "environment-after.json", guest_snapshot())
        event(root, "stability_finished")


def confirm(root, manifest, rules, selected):
    print(f"Selected {selected[0]} before independent confirmation", flush=True)
    confirmation = {**manifest, "reps": rules["confirmation_reps"]}
    grid = rows(rules, rules["short_sizes"], rules["confirmation_threads"], selected)
    blocks = [execute(root, confirmation, f"confirm-{i}", shuffled(grid, seed), selected[1], seed)
              for i, seed in enumerate(rules["confirmation_order_seeds"], 1)]
    details = comparisons(grid, blocks, rules["max_gap"])
    write_csv(root / "confirmation.csv", details[0].keys(), details)
    passed = sum(x["passed"] for x in details)
    print(f"Independent confirmation {passed}/{len(grid)}", flush=True)
    if passed != len(grid):
        write_json(root / "decision.json", {"status": "NO-GO", "policy": selected, "passed": passed,
                   "pairs": len(grid), "large_workload": "not_run_confirmation_failed",
                   "tn06": "not_run_confirmation_failed"})
        return
    grid = rows(rules, rules["large_sizes"], rules["large_threads"], selected)
    reps = {**manifest, "reps": rules["large_reps"]}
    seed = rules["large_seed"]
    accepted = execute(root, reps, "large", shuffled(grid, seed), selected[1], seed)
    write_json(root / "decision.json", {"status": "confirmation_pass", "policy": selected,
               "passed": passed, "pairs": len(details), "large_accepted": len(accepted),
               "large_expected": len(grid)})


if __name__ == "__main__":
    main()
