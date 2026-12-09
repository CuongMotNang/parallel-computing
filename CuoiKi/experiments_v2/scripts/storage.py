"""Run storage, Linux resource checks, and validation of benchmark records."""
from collections import defaultdict
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import tempfile

from matrix import GIB

MIB = 1 << 20
RESERVE = 768 * MIB


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def atomic_write(path, write):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                     dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            write(handle)
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def write_json(path, value):
    atomic_write(path, lambda handle: json.dump(value, handle, indent=2, ensure_ascii=False))


def write_csv(path, fields, rows):
    def write(handle):
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    atomic_write(path, write)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def memory():
    mem = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        key, _, value = line.partition(":")
        if key in ("MemTotal", "MemAvailable", "SwapTotal", "SwapFree"):
            mem[key] = int(value.split()[0]) * 1024
    swaps = {}
    for line in Path("/proc/vmstat").read_text().splitlines():
        key, value = line.split()
        if key in ("pswpin", "pswpout"):
            swaps[key] = int(value)
    limits = []
    cgroup = next((line[3:] for line in Path("/proc/self/cgroup").read_text().splitlines()
                   if line.startswith("0::")), None)
    if cgroup is None:
        raise RuntimeError("The resource guard requires the Linux cgroups v2 hierarchy")
    root = Path("/sys/fs/cgroup")
    group = root / cgroup.lstrip("/")
    for path in (group, *group.parents):
        if path != root and root not in path.parents:
            break
        if not (path / "memory.max").is_file():
            continue
        for name in ("memory.max", "memory.high"):
            limit = (path / name).read_text().strip()
            if limit != "max":
                current = int((path / "memory.current").read_text())
                limits.append((str(path), name, int(limit), current))
    if not (root / "cgroup.controllers").is_file():
        raise RuntimeError("The cgroups v2 mount was not found")
    available = min([mem["MemAvailable"], *(max(0, cap - used) for _, _, cap, used in limits)])
    return {"bytes": mem, "swap_pages": swaps, "available": available, "cgroup_limits": limits}


def memory_gate(config, snapshot, toolchain):
    if config.n > (1 << 27):
        return "Size exceeds 2^27"
    if config.n == (1 << 27) and config.algo == "omp_scan" and toolchain != "15.2.0":
        return "The OpenMP scratch estimate at 2^27 has evidence for GCC 15.2.0 only"
    required = config.array_bytes + RESERVE
    if required > snapshot["available"]:
        return f"RAM: need {required / GIB:.2f} GiB; available {snapshot['available'] / GIB:.2f} GiB"
    return None


def parse_output(stdout):
    parts = defaultdict(list)
    for row in csv.reader(stdout.splitlines(), strict=True):
        if not row or row[0] not in ("TEAM", "USAGE", "TIME", "PHASE", "PLACES", "PLACE", "AFFINITY"):
            raise ValueError(f"Unexpected benchmark record {row}")
        parts[row[0]].append(row[1:])
    ((actual, regions),) = parts["TEAM"]
    ((rss, major, minor),) = parts["USAGE"]
    return {
        "actual": int(actual), "regions": int(regions),
        "usage": {"peak_rss_kib": int(rss), "major_faults_timed": int(major),
                  "minor_faults_timed": int(minor)},
        "times": [[int(rep), float(sec), int(kept)] for rep, sec, kept in parts["TIME"]],
        "phases": [[int(rep), int(tid), *map(float, phases)]
                   for rep, tid, *phases in parts["PHASE"]],
        "places_info": [[int(count), int(policy)] for count, policy in parts["PLACES"]],
        "places": [[int(place), cpus] for place, cpus in parts["PLACE"]],
        "affinity": [[int(tid), int(place), int(cpu), int(ok), cpus]
                     for tid, place, cpu, ok, cpus in parts["AFFINITY"]],
    }


def validate(data, config, reps):
    if data["actual"] != config.threads:
        raise ValueError("Requested and observed team sizes differ")
    serial = config.algo == "seq"
    if (data["regions"] > 0) == serial:
        raise ValueError("Missing or unexpected observed parallel region")
    target = config.n * config.retention // 100 if config.kind == "compact" else 0
    if [row[0] for row in data["times"]] != list(range(reps)):
        raise ValueError("Measured repetition IDs are missing, duplicated or out of order")
    if any(not math.isfinite(sec) or sec <= 0 or kept != target for _, sec, kept in data["times"]):
        raise ValueError("Invalid timing or kept count")
    expected_phases = ([(r, t) for r in range(reps) for t in range(config.threads)]
                       if config.kind == "profile" else [])
    if [(r, t) for r, t, *_ in data["phases"]] != expected_phases:
        raise ValueError("Thread phase records are missing or duplicated")
    for _, _, *phases in data["phases"]:
        if len(phases) != 5 or any(not math.isfinite(x) or x < 0 for x in phases):
            raise ValueError("Invalid phase timings")
    if config.tn != "TN09":
        if any(data[key] for key in ("places", "places_info", "affinity")):
            raise ValueError("Unexpected affinity data")
        return
    ((count, policy),) = data["places_info"]
    policy_enum = {"false": 0, "close": 3, "spread": 4}
    if policy != policy_enum[config.bind] or [i for i, _ in data["places"]] != list(range(count)):
        raise ValueError("The runtime places or binding policy disagree with the configuration")
    if [row[0] for row in data["affinity"]] != list(range(config.threads)):
        raise ValueError("Affinity samples are missing or duplicated")
    places = {index: set(map(int, cpus.split("|"))) for index, cpus in data["places"]}
    for _, place, cpu, ok, cpus in data["affinity"]:
        mask = set(map(int, cpus.split("|"))) if cpus else set()
        if not ok or cpu not in mask:
            raise ValueError("CPU sample and Linux affinity mask disagree")
        if config.bind != "false" and (place not in places or mask != places[place]):
            raise ValueError("Assigned place and Linux affinity mask disagree")


def load_results(run, matrix, reps):
    by_id = {row.id: row for row in matrix}
    if len(by_id) != len(matrix):
        raise ValueError("Duplicate configuration IDs in the manifest")
    results = {}
    for path in sorted((run / "configs").glob("*.json")):
        if path.stem not in by_id:
            raise ValueError(f"Unknown configuration file {path}")
        item = read_json(path)
        if item["config_id"] != path.stem or item["run_id"] != run.name:
            raise ValueError(f"Configuration provenance mismatch in {path}")
        validate(item["data"], by_id[path.stem], reps)
        before, after = item["memory_before"], item["memory_after"]
        if (before["swap_pages"] != after["swap_pages"] or
                item["data"]["usage"]["major_faults_timed"] != 0):
            raise ValueError(f"Paging diagnostics invalidate {path}")
        results[path.stem] = item
    return results
