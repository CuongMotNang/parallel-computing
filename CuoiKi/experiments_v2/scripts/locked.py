"""Read the sealed matrix, project aliases and report locked-run coverage."""
from collections import Counter, defaultdict
from dataclasses import fields
import csv
import json
from pathlib import Path
import shutil

from matrix import Config, full
from storage import RESERVE, digest, read_json, write_csv

DOCS = Path(__file__).resolve().parents[1] / "docs"
CSV_NAME = "FINAL_EXPERIMENT_MATRIX.csv"
PLAN_NAME = "EXPERIMENT_PLAN_FINAL.md"
SHA256 = "f4d77efb39169343650009779fbed909cbf4ea07e63e2d5036f93523c65358c5"
REPS = 20
WARMUPS = 2
ORDER_SEED = 20261209
DATASET_SEED = 2026
TIMEOUT = 1200
CONFIG_FIELDS = [field.name for field in fields(Config)]
INT_FIELDS = {"n", "threads", "block", "per_thread", "retention"}
ALIASES = {"v0": "blocked", "no_double_buffer": "v4"}
COVERAGE_FIELDS = ("tn", "tier", "logical_planned", "logical_complete",
                   "independent_planned", "independent_complete")
MISSING_FIELDS = ("config_id", "measure_id", "tn", "tier", "cause")


def config(row):
    return Config(**{k: int(row[k]) if k in INT_FIELDS else row[k] for k in CONFIG_FIELDS})


def execution_key(c):
    algo = ALIASES.get(c.algo, c.algo)
    block = 0 if c.kind == "scan" and algo != "blocked_opt" or c.algo == "v0" else c.block
    return ("scan" if c.algo == "v0" else c.kind, algo, c.n, c.threads, block,
            c.bind, c.places, c.retention, c.timing_scope, c.tn == "TN09")


def read_matrix(path):
    if digest(path) != SHA256:
        raise ValueError("Locked matrix SHA-256 mismatch")
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle, strict=True))
    expected = {c.id: c for c in full()}
    by_id = {r["config_id"]: r for r in rows}
    if len(rows) != len(by_id) or set(by_id) != set(expected):
        raise ValueError("Locked matrix has invalid configuration IDs")
    owners = set()
    for key, row in by_id.items():
        c = config(row)
        measure = row["action"] == "measure"
        target = by_id[row["measure_id"]]
        tier = "extension" if c.n == 2**27 or c.tn in ("TN06", "TN07") else "required"
        if (c != expected[key] or row["action"] not in ("measure", "reuse")
                or measure != (key == row["measure_id"])
                or target["action"] != "measure"
                or execution_key(c) != execution_key(config(target))
                or row["request_tier"] != tier or row["measure_tier"] != target["request_tier"]):
            raise ValueError(f"Invalid locked row or alias {key}")
        constants = {"reps_to_run": REPS if measure else 0, "warmups_to_run": WARMUPS if measure else 0,
                     "measure_reps": REPS, "measure_warmups": WARMUPS, "timeout_s": TIMEOUT,
                     "order_seed": ORDER_SEED, "dataset_seed": DATASET_SEED,
                     "affinity_probe": int(c.tn == "TN09"), "array_bytes": c.array_bytes,
                     "minimum_available_bytes": c.array_bytes + RESERVE}
        if any(int(row[k]) != v for k, v in constants.items()) or row["timing_scope"] != c.timing_scope:
            raise ValueError(f"Invalid locked parameters {key}")
        if measure:
            kernel = execution_key(c)
            if kernel in owners:
                raise ValueError(f"Duplicate independent execution {key}")
            owners.add(kernel)
    if Counter(r["measure_tier"] for r in rows if r["action"] == "measure") != {
            "required": 869, "extension": 217}:
        raise ValueError("Unexpected locked tier sizes")
    return rows


def selection(rows, tier):
    if tier == "smoke":
        def specimen(c):
            return ((c.tn == "TN02" and c.n == 2**16 and c.threads in (1, 4)
                     and c.algo in ("seq", "blocked", "blocked_opt", "copy"))
                    or (c.tn == "TN05" and c.n == 2**20 and c.threads == 4 and c.algo == "v4")
                    or (c.tn == "TN09" and c.n == 2**20 and c.threads == 4 and c.algo == "blocked_opt"))

        physical = [r for r in rows if r["action"] == "measure" and specimen(config(r))]
        ids = {r["config_id"] for r in physical}
        logical = [r for r in rows if r["measure_id"] in ids]
    else:
        physical = [r for r in rows if r["action"] == "measure"
                    and (tier == "all" or r["measure_tier"] == tier)]
        logical = [r for r in rows if tier == "all" or r["request_tier"] == tier]
    return [config(r) for r in physical], logical


def prepare(tier):
    matrix, _ = selection(read_matrix(DOCS / CSV_NAME), tier)
    return {"tier": tier, "dataset_seed": DATASET_SEED, "order_seed": ORDER_SEED, "reps": REPS}, matrix


def snapshot(run, settings):
    path = run / "protocol"
    path.mkdir()
    for filename in (CSV_NAME, PLAN_NAME):
        shutil.copyfile(DOCS / filename, path / filename)
    read_matrix(path / CSV_NAME)
    return {**settings, "version": 1, "csv_sha256": SHA256, "plan_sha256": digest(path / PLAN_NAME)}


def validate_snapshot(run, manifest):
    info = manifest["locked"]
    if (info["version"] != 1 or info["csv_sha256"] != SHA256
            or digest(run / "protocol" / PLAN_NAME) != info["plan_sha256"]):
        raise ValueError("Locked protocol snapshot mismatch")
    matrix, _ = selection(read_matrix(run / "protocol" / CSV_NAME), info["tier"])
    if matrix != [Config(**row) for row in manifest["configurations"]]:
        raise ValueError("Manifest does not match the selected locked tier")
    if (manifest["reps"], manifest["warmups"], manifest["order_seed"],
        manifest["dataset_seed"], manifest["timeout_s"]) != (REPS, WARMUPS, ORDER_SEED, DATASET_SEED, TIMEOUT):
        raise ValueError("Manifest timing parameters differ from the locked protocol")
    for key, expected in manifest["hashes"].items():
        if digest(run / "source" / key) != expected:
            raise ValueError(f"Source snapshot changed: {key}")
    if (run / "build.json").exists():
        for key, expected in read_json(run / "build.json")["binary_sha256"].items():
            if digest(run / "bin" / key) != expected:
                raise ValueError(f"Executable changed: {key}")


def projection(run, manifest, results):
    physical, logical = selection(read_matrix(run / "protocol" / CSV_NAME), manifest["locked"]["tier"])
    planned = {c.id for c in physical}
    causes = {}
    for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["event"] in ("failed_config", "deferred"):
            causes[row["config_id"]] = row["reason"]
        elif row["event"] == "started_config":
            causes[row["config_id"]] = "attempt_interrupted_or_in_progress"
    counts = defaultdict(Counter)
    missing = []
    present = {}
    for row in logical:
        key, source = row["config_id"], row["measure_id"]
        group = counts[row["tn"], row["request_tier"]]
        group["logical_planned"] += 1
        group["independent_planned"] += key == source
        if source in results:
            present[key] = source
            group["logical_complete"] += 1
            group["independent_complete"] += key == source
        else:
            cause = causes.get(source, "not_attempted") if source in planned else "source_outside_selected_tier"
            missing.append(dict(config_id=key, measure_id=source, tn=row["tn"],
                                tier=row["request_tier"], cause=cause))
    coverage = [dict(tn=tn, tier=tier, **{field: values[field] for field in COVERAGE_FIELDS[2:]})
                for (tn, tier), values in sorted(counts.items())]
    if "required" in {r["request_tier"] for r in logical}:
        suites = [run / "tests" / f"{name}.json" for name in ("legacy", "extended")]
        complete = sum(p.exists() and read_json(p)["passed"] for p in suites)
        coverage.insert(0, dict(tn="TN01", tier="required", logical_planned=2,
                                logical_complete=complete, independent_planned=0, independent_complete=0))
    return logical, present, coverage, missing


def export_coverage(run, manifest, results):
    _, _, coverage, missing = projection(run, manifest, results)
    write_csv(run / "summary" / "coverage.csv", COVERAGE_FIELDS, coverage)
    write_csv(run / "summary" / "missing.csv", MISSING_FIELDS, missing)


def check_previous_attempts(run):
    retries = Counter()
    for line in (run / "events.jsonl").read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        if record["event"] == "failed_config":
            if not record["retryable"]:
                raise ValueError(f"Invalid benchmark attempt {record['config_id']}. See {record['log']}.")
            retries[record["config_id"]] += 1
        elif record["event"] == "deferred" and record["reason"] == "Paging observed":
            retries[record["config_id"]] += 1
    return {key for key, count in retries.items() if count >= 2}


def verify_exports(run, manifest, results):
    _, present, coverage, missing = projection(run, manifest, results)
    for name, expected in (("coverage", coverage), ("missing", missing)):
        with (run / "summary" / f"{name}.csv").open(encoding="utf-8", newline="") as handle:
            if list(csv.DictReader(handle)) != [{k: str(v) for k, v in row.items()} for row in expected]:
                raise ValueError(f"Invalid locked {name} export")
    with (run / "summary" / "statistics.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if Counter((r["config_id"], r["measure_id"]) for r in rows) != Counter(present.items()):
        raise ValueError("Invalid locked statistics or alias provenance")
