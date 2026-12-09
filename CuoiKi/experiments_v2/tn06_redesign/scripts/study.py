"""TN06 redesign build, technical checks, and explicitly gated pilot collection."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
import csv
import fcntl
from itertools import product
import json
import math
from pathlib import Path
import random
import re
import statistics as stat
import subprocess
import sys
import time
from uuid import uuid4

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent
sys.path.insert(0, str(OLD / "scripts"))
import v3
from storage import digest, memory, read_json, write_json, write_csv

COMBINED = OLD / "runs/20261209T021743Z-v3-combined-c26893a2"
REVIEW = OLD / "tn06_reviews/20261209T031518Z"
SNAPSHOT = COMBINED / "source"
METHODS = ["M0", "M1", "M2", "M3", "M4"]
COORDS = list(product((2**20, 2**23), (4, 16)))
SEEDS = [[2026121061, 2026121062], [2026121063, 2026121064]]
CAP = 900
UNIT_TIMEOUT = 60
B = 32768
REPS = 10
FLAGS = v3.FLAGS.split() + ["-Wall", "-Wextra", "-Wpedantic", "-Werror", "-D_GNU_SOURCE"]
DESIGN = ["PROPOSED_PROTOCOL.md", "ACCEPTANCE_CRITERIA.md", "EXPERIMENT_MATRIX.csv"]
PILOT_LOCK = ROOT / "evidence/review01-design-lock.json"


def new_path(prefix):
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return ROOT / "evidence" / f"{prefix}-{now}-{uuid4().hex[:6]}"


def combined_check():
    expected = read_json(REVIEW / "combined-before-sha256.json")
    actual = {str(p.relative_to(COMBINED)): digest(p) for p in COMBINED.rglob("*") if p.is_file()}
    different = sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k))
    if different or len(actual) != 8635:
        raise ValueError(f"Combined inventory differs: {different[:10]}")
    return {"files": len(actual), "all_sha256_match": True,
            "reference_sha256": digest(REVIEW / "combined-before-sha256.json")}


def design_hashes():
    paths = [ROOT / name for name in DESIGN]
    paths += sorted((ROOT / "src").glob("*")) + sorted((ROOT / "scripts").glob("*.py"))
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in paths}
    sealed = read_json(COMBINED / "manifest.json")["hashes"]
    for name, sha in sealed.items():
        if name.startswith(("experiments_v2/scripts/", "experiments_v2/protocol/")):
            if digest(OLD.parent / name) != sha:
                raise ValueError("V3 support dependency changed: " + name)
            hashes["v3-support/" + name] = sha
    return hashes


def command(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, check=True, **kwargs)


def environment():
    data = v3.runtime()
    data["compiler_sha256"] = digest(Path(v3.shutil.which("gcc")).resolve())
    if data["compiler"] != "15.2.0" or len(data["identity"]["allowed_cpus"]) < 16:
        raise ValueError("Study requires GCC 15.2.0 and 16 available CPUs")
    return data


def build(folder):
    folder.mkdir(parents=True)
    old_sources = ["src/scan.c", "src/scan.h", "src/compact.c", "experiments_v2/src/kernels.c",
                   "experiments_v2/src/kernels.h", "experiments_v2/src/tiled.inc",
                   "experiments_v2/src/team.c", "experiments_v2/src/team.h"]
    old_hashes = read_json(COMBINED / "manifest.json")["hashes"]
    for name in old_sources:
        if digest(SNAPSHOT / name) != old_hashes[name]:
            raise ValueError("Sealed source mismatch: " + name)
    log = []
    common = ["gcc", *FLAGS]
    original = SNAPSHOT / "experiments_v2/src"
    includes = ["-I", str(SNAPSHOT / "src"), "-I", str(original)]
    compile_jobs = [
        [*common, *includes, "-fopt-info-vec-all=" + str(folder / "vectorization.log"),
         str(ROOT / "src/bench.c"), str(ROOT / "src/profile.c"), str(ROOT / "src/clock.c"),
         str(SNAPSHOT / "src/scan.c"), str(original / "kernels.c"), str(original / "team.c"),
         "-Wl,--wrap=GOMP_parallel", "-o", str(folder / "bench")],
        [*common, str(ROOT / "src/timer_check.c"), "-o", str(folder / "timer_check")],
    ]
    for args in compile_jobs:
        completed = command(args, timeout=120)
        log.append({"args": args, "stdout": completed.stdout, "stderr": completed.stderr})
    write_json(folder / "build.json", {"commands": log, "original_sources": {k: old_hashes[k] for k in old_sources},
               "binary_sha256": {p: digest(folder / p) for p in ("bench", "timer_check")}})
    return read_json(folder / "build.json")["binary_sha256"]


def env(p):
    child = v3.openmp_env(p, "spread", "threads")
    child["OMP_WAIT_POLICY"] = "PASSIVE"
    return child


@contextmanager
def exclusive():
    with (OLD / "runs/.lock").open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def calculate(samples):
    avg = stat.mean(samples)
    q1, _, q3 = stat.quantiles(samples, n=4, method="inclusive")
    return dict(count=len(samples), median=stat.median(samples), mean=avg, min=min(samples), max=max(samples),
                cv=stat.stdev(samples)/avg if avg else None, q1=q1, q3=q3, iqr=q3-q1)


def parse(path, method, n, p, block, reps):
    records = defaultdict(list)
    for tag, *fields in csv.reader(path.read_text().splitlines(), strict=True):
        records[tag].append(fields)
    known = {"TEAM", "USAGE", "TIME", "TICK", "TILE", "M1", "PLACES", "PLACE", "AFFINITY"}
    if records.keys() - known or records["TEAM"] != [[str(p), "1"]]:
        raise ValueError("Bad output type or observed team")
    ((rss, major, minor, vcs, ivcs),) = [tuple(map(int, r)) for r in records["USAGE"]]
    if min(rss, minor, vcs, ivcs) < 0 or major != 0:
        raise ValueError("Major fault or invalid resource data")
    ((tick,),) = records["TICK"]
    tick = float(tick)
    ((places_count, bind),) = [tuple(map(int, r)) for r in records["PLACES"]]
    places = {int(i): set(map(int, mask.split("|"))) for i, mask in records["PLACE"]}
    if bind != 4 or set(places) != set(range(places_count)) or len(records["PLACE"]) != places_count:
        raise ValueError("Invalid OpenMP places or binding")
    if [int(r[0]) for r in records["AFFINITY"]] != list(range(p)):
        raise ValueError("Missing thread affinity")
    for _, place, cpu, ok, mask in records["AFFINITY"]:
        mask = set(map(int, mask.split("|")))
        if ok != "1" or mask != places.get(int(place)) or int(cpu) not in mask:
            raise ValueError("Affinity mismatch")
    times = [(int(i), float(t)) for i, t in records["TIME"]]
    if [i for i,t in times] != list(range(reps)) or not all(math.isfinite(t) and t > 0 for _,t in times):
        raise ValueError("Invalid repetitions")
    if not math.isfinite(tick) or tick <= 0:
        raise ValueError("Invalid timer tick")
    tile_count = math.ceil(n / (p*block))
    phases = defaultdict(list)
    phase_groups = defaultdict(list)
    expected = [(r,t,i) for r in range(reps) for t in range(p) for i in range(r%2,tile_count,2)]
    seen = []
    prior_end = {}
    totals = defaultdict(float)
    for r,t,i,*values in records["TILE"]:
        r,t,i = map(int,(r,t,i))
        a,b,c,d,e = map(float,values)
        seen.append((r,t,i))
        points = [a,d,e] if method == "M3" else [a,b,c,d,e]
        if not all(math.isfinite(x) and x > 0 for x in points) or points != sorted(points):
            raise ValueError("Invalid timestamps")
        if method == "M3" and (b != 0 or c != 0):
            raise ValueError("Unexpected fine phase in M3")
        if method == "M4" and any(x != 1.0 for x in points):
            raise ValueError("Invalid sham timestamp")
        if a < prior_end.get((r,t), 0):
            raise ValueError("Overlapping tile intervals in one thread")
        prior_end[r,t] = e
        totals[r,t] += e-a
        deltas = [y-x for x,y in zip(points,points[1:])]
        if abs(sum(deltas)-(e-a)) > tick or (method != "M4" and
                (r not in range(reps) or e-a > times[r][1] + 2*tick)):
            raise ValueError("Invalid elapsed interval")
        phases[r].append(deltas)
        if method == "M2":
            phase_groups[r].append((sum(deltas[:3]), deltas[3]))
        elif method == "M3":
            phase_groups[r].append(deltas)
    if seen != (expected if method in ("M2","M3","M4") else []):
        raise ValueError("Tile coverage differs")
    legacy_seen = []
    for r,t,*values in records["M1"]:
        r,t = int(r), int(t)
        parts = list(map(float,values))
        if len(parts) != 5 or not all(math.isfinite(x) and x >= 0 for x in parts):
            raise ValueError("Invalid M1 phase")
        if r not in range(reps) or sum(parts[:4]) > parts[4]+2*tick or parts[4] > times[r][1]+2*tick:
            raise ValueError("M1 intervals inconsistent")
        legacy_seen.append((r,t))
    if legacy_seen != (list(product(range(reps), range(p))) if method == "M1" else []):
        raise ValueError("M1 coverage differs")
    if method in ("M2", "M3"):
        if any(span > times[r][1] + 2*tile_count*tick for (r,t),span in totals.items()):
            raise ValueError("Sampled tile intervals exceed the kernel for a thread")
    phase_means = {r: [stat.mean(column) for column in zip(*ss)] for r,ss in phases.items()}
    group_means = {r: [stat.mean(column) for column in zip(*ss)] for r,ss in phase_groups.items()}
    return dict(times=[t for _,t in times], tick=tick, phase_means=phase_means,
                phase_group_means=group_means, intervals=sum(map(len,phases.values())),
                usage=dict(rss_kib=rss, voluntary=vcs, involuntary=ivcs))


def unit(binary, folder, method, n, p, block, reps, mode, timeout):
    folder.mkdir(parents=True)
    before = memory()
    # Bound sample records and arrays with spare margin for OpenMP/runtime.
    record_bound = ((n+p*block-1)//(p*block)) * p * (reps+2) * 64
    if before["available"] < 16*n + 8 + record_bound + (768 << 20):
        raise ValueError("RAM/cgroup headroom too small")
    argv = [str(binary), method, str(n), str(p), str(block), str(reps), mode]
    child = env(p)
    write_json(folder / "start.json", {"args": argv, "started_utc": datetime.now(timezone.utc).isoformat(),
               "effective_openmp": {k:v for k,v in child.items() if k.startswith("OMP_")}, "memory": before})
    with (folder / "stdout.csv").open("x") as out, (folder / "stderr.log").open("x") as err:
        rc = subprocess.run(argv, env=child, stdout=out, stderr=err, timeout=timeout).returncode
    after = memory()
    write_json(folder / "end.json", {"returncode": rc, "memory": after, "finished_utc": datetime.now(timezone.utc).isoformat(),
                                   "stdout_sha256": digest(folder / "stdout.csv")})
    if rc != 0 or before["swap_pages"] != after["swap_pages"]:
        raise ValueError(f"Technical rejection in {folder}: exit={rc}, swap counter change checked")
    return parse(folder / "stdout.csv", method, n, p, block, reps)


def timer_probe(binary, folder):
    folder.mkdir()
    summary = {}
    for p in (4,16):
        result = command([str(binary),str(p)],env=env(p),timeout=30)
        path = folder / f"p{p}.csv"
        path.write_text(result.stdout)
        (folder / f"p{p}.log").write_text(result.stderr)
        rows = list(csv.reader(result.stdout.splitlines()))
        if len(rows) != 1+p*3*4096 or rows[0][0] != "TICK":
            raise ValueError("Incomplete timer probe")
        data = [float(row[3]) for row in rows[1:]]
        summary[str(p)] = dict(tick_s=float(rows[0][1]), median_s=stat.median(data),
                               p99_s=sorted(data)[math.ceil(.99*len(data))-1],
                               zero_count=data.count(0), count=len(data), sha256=digest(path))
    write_json(folder / "summary.json",summary)
    return summary


def technical():
    root = new_path("technical")
    root.mkdir(parents=True)
    with exclusive():
        write_json(root / "environment.json",environment())
        first = build(root/"build-a")
        second = build(root/"build-b")
        if first != second:
            raise ValueError("Non-reproducible binaries")
        asm = command(["objdump","-d","--no-show-raw-insn",str(root/"build-a/bench")]).stdout
        (root/"probe-assembly.txt").write_text(asm)
        workers = re.findall(r"^[0-9a-f]+ <(sampled_scan\._omp_fn[^>]*)>:", asm, re.M)
        if len(workers) != 1:
            raise ValueError("M2/M4 require one shared worker")
        timer_probe(root/"build-a/timer_check",root/"timer")
        checked = []
        for method,(n,p,block) in product(METHODS,[(1,1,1),(33,4,3),(4099,4,128),(131089,16,1024)]):
            folder = root/"checks"/f"{method}-{n}-{p}-{block}"
            result = unit(root/"build-a/bench",folder,method,n,p,block,2,"technical",30)
            checked.append(dict(method=method,n=n,p=p,B=block,phase_rows=result["intervals"]))
        write_json(root/"checks.json",dict(passed=True,units=checked,binary_sha256=first,
                   shared_sampled_worker=workers[0],prototype_hashes=design_hashes()))
    print(root)


def matrix():
    rows = []
    for s,seeds in enumerate(SEEDS,1):
        methods = {}
        for i,(n,p) in enumerate(COORDS):
            order = METHODS.copy()
            random.Random(seeds[0]+100*i).shuffle(order)
            methods[n,p] = order
        for b,seed in enumerate(seeds,1):
            coords = COORDS.copy()
            random.Random(seed).shuffle(coords)
            index = 0
            for n,p in coords:
                for method in methods[n,p][::1 if b==1 else -1]:
                    index += 1
                    rows.append(dict(session=s,block=b,order=index,method=method,n=n,p=p,B=B,
                                     rep=REPS,warmup=2,seed_data=2026,seed_schedule=seed))
    return rows


def read_matrix():
    with (ROOT/"EXPERIMENT_MATRIX.csv").open(newline="") as f:
        rows=list(csv.DictReader(f))
    if rows != [{k:str(v) for k,v in row.items()} for row in matrix()]:
        raise ValueError("Matrix differs from locked schedule")
    return matrix()


def seal_review(technical_root):
    evidence = ROOT / "evidence"
    tech = (evidence / technical_root).resolve()
    if tech.parent != evidence or not tech.name.startswith("technical-"):
        raise ValueError("Expected the technical evidence directory name")
    checks = read_json(tech / "checks.json")
    hashes = design_hashes()
    if not checks["passed"] or len(checks["units"]) != 20 or checks["prototype_hashes"] != hashes:
        raise ValueError("Technical evidence does not cover the current design")
    fixture = command([sys.executable, "-B", str(evidence / "check_assessor.py")], timeout=60)
    fixture_log = evidence / "review01-assessor-fixtures.log"
    if PILOT_LOCK.exists():
        raise ValueError("Review01 design lock already exists")
    fixture_log.write_text(fixture.stdout + fixture.stderr)
    rows = read_matrix()
    combinations = {(r["session"], r["block"], r["n"], r["p"], r["method"]) for r in rows}
    if (len(rows), len(combinations), sum(r["rep"] for r in rows), sum(r["warmup"] for r in rows)) != (80,80,800,160):
        raise ValueError("Unexpected pilot matrix totals")
    write_json(PILOT_LOCK, dict(study_id="review01", locked_utc=datetime.now(timezone.utc).isoformat(),
                               design_sha256=hashes, matrix=dict(processes=80, reps=800, warmups=160),
                               technical_checks=str((tech / "checks.json").relative_to(ROOT)),
                               technical_sha256=digest(tech / "checks.json"), binary_sha256=checks["binary_sha256"],
                               fixture_sha256=digest(evidence / "check_assessor.py"), fixture_log_sha256=digest(fixture_log)))
    print(f"{PILOT_LOCK}: {digest(PILOT_LOCK)}")


def row_folder(root,row):
    return root / f"session-{row['session']}" / f"block-{row['block']}" / f"{row['order']:02d}-{row['method']}"


def pilot(root, session, approved):
    if not approved:
        raise ValueError("Pilot requires explicit --execute after design review")
    rows = read_matrix()
    review = None
    if root.name == "pilot-review01":
        review = read_json(PILOT_LOCK)
        if review["design_sha256"] != design_hashes():
            raise ValueError("Sources or design differ from the review01 lock")
    with exclusive():
        live = environment()
        if session == 1:
            root.mkdir(parents=True)  # New ID only, including a failed first attempt.
            start = time.monotonic()
            sha = build(root/"build")
            if review and sha != review["binary_sha256"]:
                raise ValueError("Review01 build differs from the two checked builds")
            write_json(root/"manifest.json",dict(design=design_hashes(),environment=live,binary=sha,matrix=rows,
                                                review_lock_sha256=digest(PILOT_LOCK) if review else None))
        else:
            first = read_json(root/"session-1"/"finished.json")
            if time.time()-first["epoch"] < 600:
                raise ValueError("Sessions must be at least 10 minutes apart after session 1 ends")
            start = time.monotonic()
        man = read_json(root/"manifest.json")
        if man["matrix"] != rows or man["environment"] != live or man["design"] != design_hashes():
            raise ValueError("Pilot inputs or environment changed")
        if review and man["review_lock_sha256"] != digest(PILOT_LOCK):
            raise ValueError("Review01 design lock changed")
        for name,sha in man["binary"].items():
            if digest(root/"build"/name) != sha:
                raise ValueError("Pilot binary hash mismatch")
        folder = root/f"session-{session}"
        folder.mkdir()
        write_json(folder/"before.json",v3.guest_snapshot())
        timer_probe(root/"build/timer_check",folder/"timer")
        log = folder/"telemetry"
        log.mkdir()
        try:
            with v3.sampling(log):
                for row in (r for r in rows if r["session"]==session):
                    remaining = CAP-(time.monotonic()-start)
                    if remaining <= 0:
                        raise TimeoutError("Pilot session exceeded its budget")
                    unit(root/"build/bench",row_folder(root,row),row["method"],row["n"],row["p"],B,REPS,
                         "pilot", min(UNIT_TIMEOUT, remaining))
                    print(row,flush=True)
        finally:
            write_json(folder/"after.json",v3.guest_snapshot())
        write_json(folder/"finished.json",dict(epoch=time.time(),rows=40,elapsed_s=time.monotonic()-start))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="action",required=True)
    for action in ("technical","matrix","preserve"):
        sub.add_parser(action)
    seal = sub.add_parser("seal-review01")
    seal.add_argument("technical_dir")
    pilot_parser=sub.add_parser("pilot")
    pilot_parser.add_argument("id")
    pilot_parser.add_argument("session",type=int,choices=(1,2))
    pilot_parser.add_argument("--execute",action="store_true")
    args=cli.parse_args()
    if args.action=="technical":
        technical()
    elif args.action=="matrix":
        rows=matrix()
        write_csv(ROOT/"EXPERIMENT_MATRIX.csv",rows[0].keys(),rows)
    elif args.action=="preserve":
        receipt=combined_check()
        receipt["verified_utc"]=datetime.now(timezone.utc).isoformat()
        write_json(ROOT/"evidence/combined-sha256-verification.json",receipt)
        print(receipt,flush=True)
    elif args.action=="seal-review01":
        seal_review(args.technical_dir)
    else:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}",args.id):
            cli.error("Use a valid study ID")
        pilot(ROOT/"evidence"/("pilot-"+args.id),args.session,args.execute)


if __name__=="__main__":
    main()
