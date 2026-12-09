#!/usr/bin/env python3
"""Build, test and run one isolated OpenMP campaign on Linux/WSL2."""
import argparse
from collections import Counter
import csv
from dataclasses import asdict
from datetime import datetime, timezone
import fcntl
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import random
import re
import resource
import shutil
import subprocess
import sys
from time import monotonic
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "protocol"))

from matrix import Config, MODES, TARGET_CPU
from storage import (digest, load_results, memory, memory_gate, parse_output, read_json,
                     validate, write_json)

RUNS = ROOT / "runs"
FLAGS = "-O3 -march=native -std=gnu11 -fopenmp"
BINARIES = ("bench", "test_legacy", "test_extended", "pmu_probe")
TIMEOUT_S = 1200
PASS_PATTERNS = {
    "test_legacy": r"Ket qua: 945/945 test dat",
    "test_extended": r"Extended: (\d+)/\1 PASS",
}


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def command(args, cwd=ROOT, check=True, env=None):
    return subprocess.run(args, cwd=cwd, env=env, check=check, text=True, capture_output=True,
                          timeout=TIMEOUT_S, encoding="utf-8", errors="replace")


def event(run, action, **payload):
    row = {"time_utc": stamp(), "event": action, **payload}
    with (run / "events.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(row, ensure_ascii=False) + "\n")


def host():
    hardware = json.loads(command(["lscpu", "-J"]).stdout)["lscpu"]
    model = next(x["data"] for x in hardware if x["field"] == "Model name:")
    identity = {
        "machine_id_sha256": digest(Path("/etc/machine-id")),
        "cpu_model": model,
        "kernel": platform.release(),
        "allowed_cpus": sorted(os.sched_getaffinity(0)),
        "cpuinfo_sha256": digest(Path("/sys/devices/system/cpu/online")),
        "libgomp_sha256": digest(Path(command(["gcc", "-print-file-name=libgomp.so.1"]).stdout.strip())),
    }
    return identity, hardware


def inputs():
    names = sorted(p for folder in ("src", "tests", "protocol", "scripts")
                   for p in (ROOT / folder).iterdir() if p.is_file())
    return [ROOT / "Makefile", *names, *(ROOT.parent / "src" / name
                                        for name in ("scan.c", "scan.h", "test_scan.c", "compact.c"))]


def hashes():
    return {str(path.relative_to(ROOT.parent)): digest(path) for path in inputs()}


def openmp_env(threads, bind="false", places="threads", test=False):
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(("OMP_", "GOMP_", "LD_", "ASAN_", "UBSAN_"))}
    env.update(OMP_DYNAMIC="FALSE", OMP_NUM_THREADS=str(threads), OMP_THREAD_LIMIT="16",
               OMP_MAX_ACTIVE_LEVELS="1", OMP_PROC_BIND=bind, OMP_PLACES=places, OMP_STACKSIZE="8M",
               LC_ALL="C")
    if test:
        env.update(OMP_WAIT_POLICY="PASSIVE", ASAN_OPTIONS="detect_leaks=1:halt_on_error=1",
                   UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1")
    return env


def create(mode, seed, dataset_seed, reps, sanitize, matrix, identity, hardware, locked=None):
    run_id = f'{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{mode}-{uuid4().hex[:8]}'
    run = RUNS / run_id
    run.mkdir()
    for name in ("logs", "configs"):
        (run / name).mkdir()
    source_hashes = hashes()
    for original in inputs():
        target = run / "source" / original.relative_to(ROOT.parent)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(original, target)
        if digest(target) != source_hashes[str(original.relative_to(ROOT.parent))]:
            raise RuntimeError(f"Input changed while copying {original}")
    status = command(["git", "status", "--porcelain=v1", "--untracked-files=all", "--", "."],
                     cwd=ROOT.parent).stdout
    order = list(matrix)
    random.Random(seed).shuffle(order)
    compiler = command(["gcc", "-dumpfullversion"]).stdout.strip()
    manifest = {
        "schema": 1, "run_id": run_id, "created_utc": stamp(), "mode": mode,
        "git_commit": command(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "git_branch": command(["git", "rev-parse", "--abbrev-ref", "HEAD"]).stdout.strip(),
        "working_tree_cuoiki": status.splitlines(),
        "identity": identity, "lscpu": hardware,
        "os_release": Path("/etc/os-release").read_text(), "uname": platform.uname()._asdict(),
        "compiler": compiler, "gcc_v": command(["gcc", "-v"]).stderr.strip(),
        "libgomp_path": command(["gcc", "-print-file-name=libgomp.so.1"]).stdout.strip(),
        "make": command(["make", "--version"]).stdout.splitlines()[0],
        "python": sys.version, "packages": {name: version(name) for name in ("numpy", "pandas", "matplotlib")},
        "flags": FLAGS, "warmups": 2, "reps": reps, "order_seed": seed, "dataset_seed": dataset_seed,
        "sanitize": sanitize, "timeout_s": TIMEOUT_S, "initial_memory": memory(),
        "stack_limit_bytes": resource.getrlimit(resource.RLIMIT_STACK),
        "openmp_env_defaults": {key: val for key, val in openmp_env(1).items() if key.startswith("OMP_")},
        "hashes": source_hashes, "configurations": [asdict(row) for row in matrix],
        "schedule": [row.id for row in order],
    }
    if locked:
        from locked import snapshot
        manifest["locked"] = snapshot(run, locked)
    write_json(run / "manifest.json", manifest)
    event(run, "created")
    return run, manifest


def build(run, manifest):
    build_dir = run / "bin"
    entry = run / "build.json"
    if entry.exists():
        built = read_json(entry)
        if any(digest(build_dir / path) != value for path, value in built["binary_sha256"].items()):
            raise ValueError("Run executable changed")
        return build_dir
    for path, expected in manifest["hashes"].items():
        if digest(run / "source" / path) != expected:
            raise ValueError(f"Run source snapshot changed: {path}")
    build_command = ["make", "-B", "CC=gcc", f"OPT={FLAGS}", f"BUILD={build_dir}", "all", "evidence"]
    if manifest["sanitize"]:
        build_command.append("sanitizer")
    log = run / "logs" / f"build-{uuid4().hex[:8]}.log"
    with log.open("x", encoding="utf-8") as handle:
        subprocess.run(build_command, cwd=run / "source" / ROOT.name, stdout=handle,
                       stderr=subprocess.STDOUT, env=openmp_env(1), check=True, timeout=TIMEOUT_S)
    binaries = [*BINARIES]
    if manifest["sanitize"]:
        binaries += [f"sanitized/{name}" for name in ("test_legacy", "test_extended")]
    provenance = {
        "openmp_macro": int(command([build_dir / "bench", "--openmp"], env=openmp_env(1)).stdout),
        "linkage": command(["ldd", build_dir / "bench"], env=openmp_env(1)).stdout,
        "binary_sha256": {path: digest(build_dir / path) for path in binaries},
        "log": log.name,
    }
    write_json(entry, provenance)
    return build_dir


def preflight(run, build_dir):
    path = run / "pmu.json"
    if path.exists():
        return
    sources = sorted(p.name for p in Path("/sys/bus/event_source/devices").glob("*"))
    data = {
        "events_exposed": sources, "perf_binary": shutil.which("perf"),
        "perf_event_paranoid": Path("/proc/sys/kernel/perf_event_paranoid").read_text().strip(),
        "linux_event_open": command([build_dir / "pmu_probe"], env=openmp_env(1)).stdout.splitlines(),
        "dram_bytes_measured": False,
    }
    write_json(path, data)


def correctness(run, build_dir, sanitize):
    suites = {"legacy": build_dir / "test_legacy", "extended": build_dir / "test_extended"}
    if sanitize:
        suites.update({f"sanitized_{name}": build_dir / "sanitized" / path.name
                       for name, path in tuple(suites.items())})
    for name, executable in suites.items():
        path = run / "tests" / f"{name}.json"
        if path.exists() and read_json(path)["passed"]:
            continue
        start = stamp()
        clock = monotonic()
        result = command([executable], check=False, env=openmp_env(1, test=True))
        output = result.stdout + result.stderr
        pattern = PASS_PATTERNS[executable.name]
        match = re.search(pattern, result.stdout)
        passed = result.returncode == 0 and match is not None
        if executable.name == "test_legacy":
            passed &= "Vi du Blelloch: 3 4 11 11 15 16 22 25 " in result.stdout
        log = run / "logs" / f"{name}-{uuid4().hex[:8]}.log"
        log.write_text(output, encoding="utf-8")
        write_json(path, {"passed": passed, "returncode": result.returncode, "started_utc": start,
                          "finished_utc": stamp(), "elapsed_s": monotonic() - clock,
                          "summary": match[0] if match else "", "log": log.name})
        if not passed:
            raise RuntimeError(f"Correctness suite {name} failed, see {log}")


def measure(run, build_dir, manifest, config, wait_policy=None):
    before = memory()
    blocked = memory_gate(config, before, manifest["compiler"])
    if blocked:
        event(run, "deferred", config_id=config.id, reason=blocked, memory=before)
        return "deferred"
    args = [str(build_dir / "bench"), config.kind, config.algo, str(config.n), str(config.threads),
            str(config.block), str(manifest["reps"]), str(manifest["dataset_seed"]),
            str(max(0, config.retention)), str(int(config.tn == "TN09"))]
    start = stamp()
    clock = monotonic()
    event(run, "started_config", config_id=config.id)
    completed = None
    try:
        env = openmp_env(config.threads, config.bind, config.places)
        if wait_policy:
            env["OMP_WAIT_POLICY"] = wait_policy
        usage_before = resource.getrusage(resource.RUSAGE_CHILDREN)
        completed = command(args, check=False, env=env)
        usage_after = resource.getrusage(resource.RUSAGE_CHILDREN)
        elapsed = monotonic() - clock
        if completed.returncode:
            raise RuntimeError(f"Benchmark exited {completed.returncode}")
        data = parse_output(completed.stdout)
        validate(data, config, manifest["reps"])
        after = memory()
        if before["swap_pages"] != after["swap_pages"] or data["usage"]["major_faults_timed"]:
            event(run, "deferred", config_id=config.id, reason="Paging observed", usage=data["usage"],
                  memory_before=before, memory_after=after)
            return "deferred"
        path = run / "configs" / f"{config.id}.json"
        if path.exists():
            raise RuntimeError(f"Duplicate configuration {path}")
        write_json(path, {"run_id": run.name, "config_id": config.id, "started_utc": start,
                          "finished_utc": stamp(), "process_elapsed_s": elapsed,
                          "memory_before": before, "memory_after": after, "data": data,
                          "process_context_switches": {
                              name: getattr(usage_after, field) - getattr(usage_before, field)
                              for name, field in (("voluntary", "ru_nvcsw"), ("involuntary", "ru_nivcsw"))
                          }})
        event(run, "finished_config", config_id=config.id)
        return "complete"
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        log = run / "logs" / f"{config.id}-{uuid4().hex[:8]}.log"
        output = completed.stderr + "\n" + completed.stdout if completed else ""
        log.write_text(f"{exc}\n{output}", encoding="utf-8")
        retryable = isinstance(exc, (OSError, subprocess.TimeoutExpired))
        event(run, "failed_config", config_id=config.id, reason=str(exc), log=log.name,
              retryable=retryable)
        print(f"{config.id} failed: {exc}", file=sys.stderr)
        return "failed"


def show_matrix(mode):
    matrix = list(MODES[mode]())
    assert len({c.id for c in matrix}) == len(matrix)
    for tn, count in sorted(Counter(c.tn for c in matrix).items()):
        print(f"{tn}: {count}")
    print(f"Timing configurations: {len(matrix)}; TN01: 2 suites")


def campaign(run, manifest):
    from summarize import export

    matrix = [Config(**row) for row in manifest["configurations"]]
    by_id = {row.id: row for row in matrix}
    if Counter(manifest["schedule"]) != Counter(row.id for row in matrix) or len(by_id) != len(matrix):
        raise ValueError("Run schedule has missing or duplicate IDs")
    if manifest["run_id"] != run.name:
        raise ValueError("Run ID differs from its directory")
    results = load_results(run, matrix, manifest["reps"])
    if "locked" in manifest:
        from locked import validate_snapshot
        validate_snapshot(run, manifest)
    if (run / "state.json").exists() and read_json(run / "state.json")["status"] == "complete":
        if len(results) != len(matrix):
            raise ValueError("Completed run has missing configurations")
        print(f"{run.name}: already complete ({len(matrix)} configurations)")
        return 0

    start = stamp()
    previous = read_json(run / "state.json") if (run / "state.json").exists() else {}
    first = previous.get("first_start_utc", start)
    status = "failed"
    attempts = {}
    event(run, "session_started")
    write_json(run / "state.json", {"status": "running", "first_start_utc": first,
                                   "last_start_utc": start, "complete": len(results)})
    try:
        build_dir = build(run, manifest)
        preflight(run, build_dir)
        correctness(run, build_dir, manifest["sanitize"])
        if "locked" in manifest:
            from locked import check_previous_attempts
            exhausted = check_previous_attempts(run)
        else:
            exhausted = set()
        for i, key in enumerate(manifest["schedule"], 1):
            if key not in results and key not in exhausted:
                row = by_id[key]
                attempts[key] = measure(run, build_dir, manifest, row)
                if i == 1 or i % 25 == 0 or i == len(matrix):
                    print(f"{run.name} [{i}/{len(matrix)}] {row.tn}: {attempts[key]}", flush=True)
                if "locked" in manifest and attempts[key] == "failed":
                    check_previous_attempts(run)
        status = "complete" if not exhausted and set(attempts.values()) <= {"complete"} else "partial"
    except KeyboardInterrupt:
        status = "interrupted"
    finally:
        try:
            results = load_results(run, matrix, manifest["reps"])
            export(run, matrix, manifest, results)
            if "locked" in manifest:
                from locked import export_coverage
                export_coverage(run, manifest, results)
        except BaseException:
            status = "interrupted" if status == "interrupted" else "failed"
            raise
        finally:
            write_json(run / "state.json", {
                "status": status, "first_start_utc": first, "last_start_utc": start, "last_end_utc": stamp(),
                "complete": len(results), "planned": len(matrix),
                "failed_last_session": [key for key, val in attempts.items() if val == "failed"],
                "deferred_last_session": [key for key, val in attempts.items() if val == "deferred"],
            })
            event(run, "session_finished", status=status, complete=len(results))
    print(f"{run.name}: {status} ({len(results)}/{len(matrix)})", flush=True)
    return {"complete": 0, "interrupted": 130}.get(status, 2)


def existing(run_id):
    if not re.fullmatch(r"\d{8}T\d{6}Z-(smoke|pilot|full|locked|locked-smoke)-[0-9a-f]{8}", run_id):
        raise ValueError("Invalid Run ID")
    run = RUNS / run_id
    if not run.is_dir() or run.is_symlink():
        raise ValueError(f"Run ID not found: {run_id}")
    return run, read_json(run / "manifest.json")


def verify(run, manifest):
    matrix = [Config(**row) for row in manifest["configurations"]]
    results = load_results(run, matrix, manifest["reps"])
    raw = run / "raw" / "timings.csv"
    with raw.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    observed = Counter((row["run_id"], row["config_id"], int(row["rep"])) for row in rows)
    expected = {(run.name, key, r): 1 for key in results for r in range(manifest["reps"])}
    if observed != expected:
        raise ValueError("Exported timings have missing, unknown or duplicate repetition IDs")
    if "locked" in manifest:
        from locked import validate_snapshot, verify_exports
        validate_snapshot(run, manifest)
        for row in rows:
            item = results[row["config_id"]]
            _, sec, kept = item["data"]["times"][int(row["rep"])]
            if (float(row["time_s"]), int(row["kept"]), int(row["threads_actual"])) != (
                    sec, kept, item["data"]["actual"]):
                raise ValueError("Locked timing export does not match accepted measurements")
        verify_exports(run, manifest, results)
    print(f"{run.name}: {len(results)}/{len(matrix)} configurations, {len(rows)} unique timings")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("matrix", "run"):
        sub = actions.add_parser(action)
        sub.add_argument("mode", choices=MODES)
        if action == "run":
            sub.add_argument("--execute", action="store_true", help="Required to start a full campaign")
            sub.add_argument("--sanitize", action="store_true")
            sub.add_argument("--reps", type=int)
            sub.add_argument("--order-seed", type=int, default=20261209)
            sub.add_argument("--dataset-seed", type=int, default=2026)
    locked_cmd = actions.add_parser("locked")
    locked_cmd.add_argument("tier", choices=("required", "extension", "all", "smoke"))
    locked_cmd.add_argument("--execute", action="store_true")
    locked_cmd.add_argument("--gate-run", help="Independent stability Run ID")
    for action in ("resume", "verify", "status"):
        sub = actions.add_parser(action)
        sub.add_argument("run_id")
    args = parser.parse_args()
    if args.action == "matrix":
        show_matrix(args.mode)
        return 0
    if args.action == "verify":
        return verify(*existing(args.run_id))
    if args.action == "status":
        run, manifest = existing(args.run_id)
        state = read_json(run / "state.json") if (run / "state.json").exists() else {}
        print(f"{run.name}: {state.get('status', 'created')} "
              f"({len(list((run / 'configs').glob('*.json')))}/{len(manifest['schedule'])})")
        return 0
    if args.action == "locked" and args.tier != "smoke" and not args.execute:
        parser.error("Locked campaign requires --execute")
    if args.action == "run" and args.mode == "full" and not args.execute:
        parser.error("Full campaign requires --execute")
    if platform.system() != "Linux":
        parser.error("Run inside Linux/WSL2")
    RUNS.mkdir(exist_ok=True)
    with (RUNS / ".lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("Another v2 campaign is running")
        identity, hardware = host()
        if args.action == "resume":
            run, manifest = existing(args.run_id)
            if manifest["identity"] != identity or manifest["hashes"] != hashes():
                raise ValueError("Run host, runtime or implementation differs from the recorded snapshot")
            if manifest["mode"] == "locked":
                from go_gate import check
                acceptance = manifest["locked"].get("gate", {})
                if check(acceptance.get("run_id"), manifest["locked"]["tier"], identity) != acceptance:
                    raise ValueError("The locked run's gate evidence changed")
            return campaign(run, manifest)
        if args.action == "locked":
            from locked import prepare
            settings, matrix = prepare(args.tier)
            if args.tier != "smoke" and TARGET_CPU not in identity["cpu_model"]:
                parser.error(f"The locked campaign is defined for {TARGET_CPU}")
            if args.tier != "smoke":
                from go_gate import check
                settings["gate"] = check(args.gate_run, args.tier, identity)
            soft_stack = resource.getrlimit(resource.RLIMIT_STACK)[0]
            if soft_stack != resource.RLIM_INFINITY and soft_stack < (1 << 20):
                parser.error("Set the process stack limit to at least 1 MiB")
            if len(identity["allowed_cpus"]) < max(c.threads for c in matrix):
                parser.error("The process CPU affinity mask is too small for this matrix")
            run, manifest = create("locked-smoke" if args.tier == "smoke" else "locked",
                                   settings["order_seed"], settings["dataset_seed"], settings["reps"],
                                   False, matrix, identity, hardware, locked=settings)
            print(f"Run ID {run.name}", flush=True)
            return campaign(run, manifest)
        reps = args.reps if args.reps is not None else {"smoke": 2, "pilot": 3, "full": 10}[args.mode]
        if not (1 <= reps <= 30) or (args.mode == "full" and reps < 10):
            parser.error("Use 1–30 repetitions for smoke/pilot and 10–30 for full")
        if not (0 <= args.dataset_seed < 1 << 64):
            parser.error("Dataset seed must fit uint64")
        if args.mode == "full" and TARGET_CPU not in identity["cpu_model"]:
            parser.error(f"The full campaign is defined for {TARGET_CPU}")
        soft_stack = resource.getrlimit(resource.RLIMIT_STACK)[0]
        if soft_stack != resource.RLIM_INFINITY and soft_stack < (1 << 20):
            parser.error("Set the process stack limit to at least 1 MiB")
        if len(identity["allowed_cpus"]) < max(row.threads for row in MODES[args.mode]()):
            parser.error("The process CPU affinity mask is too small for this matrix")
        matrix = list(MODES[args.mode]())
        run, manifest = create(args.mode, args.order_seed, args.dataset_seed, reps, args.sanitize,
                               matrix, identity, hardware)
        print(f"Run ID {run.name}", flush=True)
        return campaign(run, manifest)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(2)
