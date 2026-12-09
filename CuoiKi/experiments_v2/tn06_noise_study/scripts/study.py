"""Build and verify the TN06 A/A prototype or execute a separately approved session."""
import argparse
from collections import defaultdict
from contextlib import contextmanager
import csv
from datetime import datetime, timezone
import fcntl
from itertools import product
import math
import os
from pathlib import Path
import platform
import random
import re
import shutil
import statistics as stat
import subprocess
import sys
import time
from uuid import uuid4

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT.parent
sys.path.insert(0, str(BASE / "scripts"))
import v3
from storage import digest, memory, read_json, write_csv, write_json

COMBINED = BASE / "runs/20261209T021743Z-v3-combined-c26893a2"
REVIEW = BASE / "tn06_redesign/evidence/pilot-review01"
REDESIGN = BASE / "tn06_redesign"
COORDS = list(product((2**20, 2**23), (4, 16)))
DESIGNS = {"D0": ("single", 1), "D1": ("grouped", 1), "D2": ("interleaved", 1),
           "D3": ("interleaved", 8), "D4": ("interleaved", 32)}
SESSIONS = 6
PAIRS = 12
BLOCK = 32768
CAP = 900
MANIFEST_DOCS = ("AA_EXPERIMENT_DESIGN.md","BENCHMARK_NOISE_ANALYSIS_PLAN.md","M3_MEASUREMENT_PROPOSAL.md",
                 "ACCEPTANCE_CRITERIA.md","EXPERIMENT_MATRIX.csv","EXECUTION_PLAN.md")


def utc():
    return datetime.now(timezone.utc).isoformat()


def matrix():
    rows = []
    for session in range(1, SESSIONS + 1):
        for block in (1, 2):
            seed = 2026121100 + 10*session + block
            rng = random.Random(seed)
            order = list(product(COORDS, DESIGNS))
            rng.shuffle(order)
            for pos, ((n, p), design) in enumerate(order, 1):
                mode, batch = DESIGNS[design]
                if mode == "grouped":
                    lead = "A" if (session + block + COORDS.index((n,p))) % 2 else "B"
                    schedule = lead * PAIRS
                else:
                    tokens = list("A"*(PAIRS//2) + "B"*(PAIRS//2))
                    rng.shuffle(tokens)
                    schedule = "".join(tokens)
                rows.append(dict(session=session, block=block, order=pos, design=design, n=n, p=p,
                                 B=BLOCK, mode=mode, K=batch, pairs=PAIRS, first_labels=schedule,
                                 process_count=2*PAIRS if mode=="single" else 1,
                                 warmups_per_process=2, seed_schedule=seed, seed_data=2026))
    return rows


def read_matrix():
    with (ROOT/"EXPERIMENT_MATRIX.csv").open(newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        headers = reader.fieldnames
    expected = matrix()
    if headers != list(expected[0]) or rows != [{k:str(v) for k,v in r.items()} for r in expected]:
        raise ValueError("Experiment matrix differs from the defined schedule")
    return expected


def input_paths():
    originals = ["src/scan.c","src/scan.h","src/compact.c","experiments_v2/src/kernels.c",
                 "experiments_v2/src/kernels.h","experiments_v2/src/tiled.inc","experiments_v2/src/team.c",
                 "experiments_v2/src/team.h"]
    source = COMBINED/"source"
    old_hashes = read_json(COMBINED/"manifest.json")["hashes"]
    paths = {source/name: old_hashes[name] for name in originals}
    redesign_hashes = read_json(REDESIGN/"evidence/review01-design-lock.json")["design_sha256"]
    for name in ("profile.h","profile.c","clock.c","timer_check.c"):
        paths[REDESIGN/"src"/name] = redesign_hashes["src/"+name]
    for path, sha in paths.items():
        if digest(path)!=sha:
            raise ValueError(f"Input differs from its prior seal: {path}")
    return paths


def design_hashes():
    paths = [ROOT/name for name in MANIFEST_DOCS]
    paths += sorted((ROOT/"src").glob("*.c")) + sorted((ROOT/"scripts").glob("*.py"))
    return {str(p.relative_to(BASE)):digest(p) for p in paths} | {
        str(p.relative_to(BASE)):sha for p,sha in input_paths().items()
    } | {str(p.relative_to(BASE)):digest(p) for p in [BASE/"scripts"/x for x in
          ("storage.py","run.py","stability.py","validate_environment.py","v3.py","v3_sampling.py","sample_windows_v3.ps1","locked.py")]
          + [BASE/"protocol/matrix.py"]}


def preserve():
    reference=BASE/"tn06_reviews/20261209T031518Z/combined-before-sha256.json"
    expected=read_json(reference)
    observed={str(path.relative_to(COMBINED)):digest(path) for path in COMBINED.rglob("*") if path.is_file()}
    different=sorted(key for key in expected.keys() | observed.keys() if expected.get(key)!=observed.get(key))
    if different or len(observed)!=8635:
        raise ValueError(f"Combined differs from earlier inventory: {different[:10]}")
    receipt=dict(verified_utc=utc(), files=len(observed), combined_run_id=COMBINED.name,
                 all_sha256_match=True, reference_sha256=digest(reference))
    write_json(ROOT/"evidence/combined-sha256-verification.json",receipt)
    print(receipt,flush=True)


def cmd(args, **kwargs):
    return subprocess.run(args, text=True, capture_output=True, check=True, **kwargs)


def environment():
    cpu, hardware = v3.host()
    run = dict(identity=cpu, lscpu=hardware, gcc=cmd(["gcc","-dumpfullversion"]).stdout.strip(),
               gcc_sha256=digest(Path(shutil.which("gcc")).resolve()), flags=v3.FLAGS,
               kernel=platform.release(), architecture=platform.machine(),
               boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
               host_kind="WSL2" if "microsoft" in platform.release().lower() else "linux")
    if run["host_kind"]=="WSL2":
        run["wsl_conditions"]=v3.runtime()
    if run["gcc"]!="15.2.0" or len(cpu["allowed_cpus"])<16:
        raise ValueError("Study requires GCC 15.2.0 and 16 available CPUs")
    return run


def build(folder):
    sources = input_paths()
    folder.mkdir(parents=True)
    older = COMBINED/"source"
    original = older/"experiments_v2/src"
    rest = [str(p) for p in (older/"src/scan.c",original/"kernels.c",original/"team.c",
                             REDESIGN/"src/profile.c",REDESIGN/"src/clock.c",ROOT/"src/paired.c")]
    flags = ["gcc",*v3.FLAGS.split(),"-Wall","-Wextra","-Wpedantic","-Werror","-D_GNU_SOURCE"]
    commands = [
        [*flags,"-I",str(older/"src"),"-I",str(original),"-I",str(REDESIGN/"src"),
         *rest,"-Wl,--wrap=GOMP_parallel","-o",str(folder/"paired")],
        [*flags,str(REDESIGN/"src/timer_check.c"),"-o",str(folder/"timer_check")],
    ]
    logs = []
    for args in commands:
        result=cmd(args,timeout=120)
        logs.append(dict(command=args,stdout=result.stdout,stderr=result.stderr))
    hashes = {name:digest(folder/name) for name in ("paired","timer_check")}
    write_json(folder/"build.json",dict(commands=logs,binaries=hashes,inputs={str(k):v for k,v in sources.items()}))
    return hashes


def env(p):
    child = v3.openmp_env(p,"spread","threads")
    child["OMP_WAIT_POLICY"]="PASSIVE"
    return child


@contextmanager
def lock():
    with (BASE/"runs/.lock").open("a") as handle:
        fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def unit_order(mode, schedule):
    if mode=="single":
        return [(0,schedule[0])]
    other={"A":"B","B":"A"}
    if mode=="grouped":
        return [(i,label) for label in (schedule[0],other[schedule[0]]) for i in range(len(schedule))]
    return [(i,label) for i,lead in enumerate(schedule) for label in (lead,other[lead])]


def parse(path, mode, schedule, k, n, p, block, variant):
    records = defaultdict(list)
    with path.open(newline="") as f:
        for tag,*fields in csv.reader(f,strict=True):
            records[tag].append(fields)
    if records.keys()-{"TEAM","USAGE","TICK","AFFINITY","PLACES","PLACE","UNIT","TILE"}:
        raise ValueError("Unknown stdout record")
    if records["TEAM"]!=[[str(p),"1"]]:
        raise ValueError("Wrong team")
    ((rss,maj,minor,vol,invol),)=[tuple(map(int,r)) for r in records["USAGE"]]
    if maj!=0 or min(rss,minor,vol,invol)<0:
        raise ValueError("Paging or invalid counter")
    ((count,bind),)=[tuple(map(int,r)) for r in records["PLACES"]]
    masks={int(i):set(map(int,value.split("|"))) for i,value in records["PLACE"]}
    if bind!=4 or set(masks)!=set(range(count)) or len(records["PLACE"])!=count:
        raise ValueError("Invalid places")
    if [int(r[0]) for r in records["AFFINITY"]]!=list(range(p)):
        raise ValueError("Missing affinity")
    for _,place,cpu,ok,mask in records["AFFINITY"]:
        cpus=set(map(int,mask.split("|")))
        if ok!="1" or int(cpu) not in cpus or cpus!=masks.get(int(place)):
            raise ValueError("Affinity differs")
    ((tick,),)=records["TICK"]
    if not math.isfinite(float(tick)) or float(tick)<=0:
        raise ValueError("Invalid timer tick")
    seen=[]
    values={}
    for pos,key,label,calls,seconds in records["UNIT"]:
        key=int(key)
        seconds=float(seconds)
        if not math.isfinite(seconds) or seconds<=0 or int(calls)!=k or int(pos)!=len(seen):
            raise ValueError("Invalid timing window")
        seen.append((key,label))
        values[key,label]=seconds
    if seen!=unit_order(mode,schedule):
        raise ValueError("Observed order differs from planned pairing")
    tiles=(n+p*block-1)//(p*block)
    observed=[]
    for pair,label,batch,thread,tile,*raw in records["TILE"]:
        key,batch,thread,tile=map(int,(pair,batch,thread,tile))
        a,b,c,d,e=map(float,raw)
        stamps=[a,b,c,d,e] if variant=="AM2" else [a,d,e]
        if (label!="B" or (key,label) not in values or not all(math.isfinite(x) and x>0 for x in stamps)
            or stamps!=sorted(stamps) or (variant!="AM2" and (b!=0 or c!=0))
            or (variant=="AM3SHAM" and stamps!=[1,1,1]) or e-a>values[key,label]+2*float(tick)):
            raise ValueError("Invalid sampled time window")
        observed.append((key,batch,thread,tile))
    expected = [(pair,j,t,tile) for pair,label in seen if label=="B" and variant!="AA"
                for j in range(k) for t in range(p) for tile in range((pair+j)%2,tiles,2)]
    if observed!=expected:
        raise ValueError("Sampled tiles do not match parity coverage")
    return values, dict(rss_kib=rss,minor_faults=minor,voluntary=vol,involuntary=invol,phase_records=len(observed))


def process(binary, folder, n, p, block, k, variant, mode, schedule, technical, timeout):
    folder.mkdir(parents=True)
    before=memory()
    reserve=(768<<20) + 16*n + 8
    if variant!="AA":
        reserve += ((n+p*block-1)//(p*block))*p*k*(len(schedule)*2+1)*64
    if before["available"]<reserve:
        raise ValueError("Insufficient guest or cgroup memory")
    child=env(p)
    args=[str(binary),str(n),str(p),str(block),str(k),variant,mode,schedule,"technical" if technical else "study"]
    write_json(folder/"start.json",dict(utc=utc(),args=args,memory=before,
               effective={a:b for a,b in child.items() if a.startswith("OMP_")}))
    with (folder/"stdout.csv").open("x") as out, (folder/"stderr.log").open("x") as err:
        rc=subprocess.run(args,env=child,stdout=out,stderr=err,timeout=timeout).returncode
    after=memory()
    write_json(folder/"end.json",dict(utc=utc(),returncode=rc,memory=after,
                                    stdout_sha256=digest(folder/"stdout.csv")))
    if rc!=0 or before["swap_pages"]!=after["swap_pages"]:
        raise ValueError(f"Unsafe process result: {folder}")
    return parse(folder/"stdout.csv",mode,schedule,k,n,p,block,variant)


def process_specs(row):
    schedule, mode = row["first_labels"], row["mode"]
    if mode=="single":
        for i,lead in enumerate(schedule):
            for label in (lead,"B" if lead=="A" else "A"):
                yield f"pair-{i:02d}-{label}",mode,label,i
    else:
        yield "paired",mode,schedule,None


def row_path(session_path,row):
    return session_path/f"block-{row['block']}"/f"{row['order']:02d}-{row['design']}"


def technical():
    root=ROOT/"evidence"/f"technical-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:6]}"
    root.mkdir(parents=True)
    with lock():
        runtime=environment()
        one,two=build(root/"a"),build(root/"b")
        if one!=two:
            raise ValueError("Binary not reproducible")
        checks=[]
        cases=[("AA","single","B",1),("AA","grouped","AAA",1),("AA","interleaved","AB",1),
               ("AA","interleaved","BA",8),("AA","interleaved","AB",32),
               ("AM3","interleaved","AB",2),("AM3SHAM","interleaved","BA",2),("AM2","interleaved","AB",2)]
        for i,(variant,mode,schedule,k) in enumerate(cases):
            for n,p,block in ((33,4,3),(4099,16,128)):
                values, usage=process(root/"a/paired",root/f"case-{i}-{p}",n,p,block,k,variant,mode,schedule,True,60)
                checks.append(dict(variant=variant,mode=mode,n=n,p=p,k=k,windows=len(values),**usage))
        asm = cmd(["nm",str(root/"a/paired")]).stdout
        workers=[line.split()[-1] for line in asm.splitlines() if "sampled_scan._omp_fn" in line]
        if len(workers)!=1:
            raise ValueError("Expected one shared worker for real and sham timing")
        clocks=[]
        for p in (4,16):
            probe=cmd([str(root/"a/timer_check"),str(p)],env=env(p),timeout=30)
            clock_path=root/f"timer-p{p}.csv"
            clock_path.write_text(probe.stdout)
            lines=list(csv.reader(probe.stdout.splitlines()))
            values=[float(row[3]) for row in lines[1:]]
            if lines[0][0]!="TICK" or len(values)!=p*3*4096 or min(values)<0 or not all(map(math.isfinite,values)):
                raise ValueError("Invalid timer probe")
            clocks.append(dict(p=p,median_s=stat.median(values),p99_s=sorted(values)[math.ceil(.99*len(values))-1],
                               count=len(values),sha256=digest(clock_path)))
        write_json(root/"verification.json",dict(passed=True,environment=runtime,binaries=one,
                   worker=workers[0],checks=checks,clocks=clocks,design_sha256=design_hashes()))
    print(root,flush=True)


def preflight_path(run_id):
    return ROOT/"evidence"/f"{run_id}-preflight-lock.json"


def checked_technical(technical_dir):
    tech=(ROOT/"evidence"/technical_dir).resolve()
    if tech.parent!=ROOT/"evidence" or not tech.name.startswith("technical-"):
        raise ValueError("Use a technical evidence directory name")
    receipt=read_json(tech/"verification.json")
    design=design_hashes()
    if not receipt["passed"] or len(receipt["checks"])!=16 or design!=receipt["design_sha256"]:
        raise ValueError("Technical checks do not match current design")
    if any(digest(tech/build_dir/name)!=sha for build_dir in ("a","b")
           for name,sha in receipt["binaries"].items()):
        raise ValueError("Technical binary changed")
    return tech,receipt,design


def seal_preflight(run_id,technical_dir):
    if (ROOT/"evidence"/f"aa-{run_id}").exists() or preflight_path(run_id).exists():
        raise ValueError("Preflight or campaign already exists")
    rows=read_matrix()
    tech,receipt,design=checked_technical(technical_dir)
    fixture=cmd([sys.executable,"-B",str(ROOT/"scripts/check_design.py")],timeout=60)
    fixture_log=ROOT/"evidence"/f"{run_id}-preflight-fixtures.log"
    fixture_log.write_text(fixture.stdout+fixture.stderr)
    sealed=dict(run_id=run_id,created=utc(),design=design,binaries=receipt["binaries"],
                technical_directory=tech.name,technical_sha256=digest(tech/"verification.json"),
                fixture_log_sha256=digest(fixture_log),
                planned=dict(rows=len(rows),pairs=sum(r["pairs"] for r in rows),windows=2*sum(r["pairs"] for r in rows),
                             processes=sum(r["process_count"] for r in rows),calls=sum(2*r["pairs"]*r["K"] for r in rows),
                             warmups=sum(r["process_count"]*r["warmups_per_process"] for r in rows)))
    write_json(preflight_path(run_id),sealed)
    print(f"Preflight locked: {preflight_path(run_id)} SHA-256 {digest(preflight_path(run_id))}",flush=True)


def campaign(case, session, executed, technical_dir):
    if not executed:
        raise ValueError("Explicit approval and --execute are required for a formal A/A session")
    from assess import assess, completed_prefix
    rows=read_matrix()
    tech,receipt,design=checked_technical(technical_dir)
    run_id=case.name.removeprefix("aa-")
    seal=preflight_path(run_id)
    preflight=read_json(seal)
    if (preflight["run_id"]!=run_id or preflight["design"]!=design or preflight["binaries"]!=receipt["binaries"]
        or preflight["technical_directory"]!=tech.name or preflight["technical_sha256"]!=digest(tech/"verification.json")
        or preflight["fixture_log_sha256"]!=digest(ROOT/"evidence"/f"{run_id}-preflight-fixtures.log")):
        raise ValueError("Sealed preflight evidence differs")
    with lock():
        if session>1:
            if completed_prefix(case)!=session-1:
                raise ValueError("Run only the next session of the locked schedule")
            last=assess(case,persist=False)
            if last["status"]!="CONTINUE":
                raise ValueError(f"Campaign already stopped: {last['status']}")
        start=time.monotonic()
        runtime=environment()
        if runtime["host_kind"]!="WSL2":
            raise ValueError("Native Linux requires a distinct approved protocol")
        if session==1:
            case.mkdir(parents=True)
            binary_hashes=build(case/"build")
            if binary_hashes!=receipt["binaries"]:
                raise ValueError("Campaign build does not match technical build")
            write_json(case/"manifest.json",dict(created=utc(),design=design,matrix=rows,environment=runtime,
                       binaries=binary_hashes,technical_sha256=digest(tech/"verification.json"),preflight_sha256=digest(seal)))
            write_json(case/"manifest-seal.json",dict(sha256=digest(case/"manifest.json")))
        else:
            previous=read_json(case/f"session-{session-1}/finished.json")
            if time.time()-previous["epoch"]<1800:
                raise ValueError("At least 30 minutes between sessions")
            today=datetime.now(timezone.utc).date()
            prior_date=datetime.fromtimestamp(previous["epoch"],timezone.utc).date()
            if session % 2 == 1 and today<=prior_date:
                raise ValueError("Session pairs must be on three different UTC dates")
            if session % 2 == 0 and today!=prior_date:
                raise ValueError("Two predeclared sessions per UTC date")
        m=read_json(case/"manifest.json")
        same={key:value for key,value in runtime.items() if key not in ("boot_id","lscpu")}
        original={key:value for key,value in m["environment"].items() if key not in ("boot_id","lscpu")}
        if (m["matrix"]!=rows or m["design"]!=design or same!=original
            or m["preflight_sha256"]!=digest(seal)
            or digest(case/"manifest.json")!=read_json(case/"manifest-seal.json")["sha256"]
            or any(digest(case/"build"/name)!=sha for name,sha in m["binaries"].items())):
            raise ValueError("Run provenance changed")
        session_path=case/f"session-{session}"
        session_path.mkdir()
        write_json(session_path/"environment.json",runtime)
        log=session_path/"telemetry"
        log.mkdir()
        with v3.sampling(log):
            for row in (r for r in rows if r["session"]==session):
                for name,mode,schedule,_ in process_specs(row):
                    remaining=CAP-(time.monotonic()-start)
                    if remaining<=0:
                        raise TimeoutError("Session budget exhausted")
                    process(case/"build/paired",row_path(session_path,row)/name,row["n"],row["p"],
                            row["B"],row["K"],"AA",mode,schedule,False,min(60,remaining))
        write_json(session_path/"finished.json",dict(epoch=time.time(),seconds=time.monotonic()-start))
        print(f"{case.name} session {session} complete",flush=True)
        assess(case)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="action",required=True)
    sub.add_parser("matrix")
    sub.add_parser("technical")
    sub.add_parser("preserve")
    seal=sub.add_parser("seal")
    seal.add_argument("id")
    seal.add_argument("--technical",required=True)
    trial=sub.add_parser("aa")
    trial.add_argument("id")
    trial.add_argument("session",type=int,choices=range(1,SESSIONS+1))
    trial.add_argument("--technical",required=True)
    trial.add_argument("--execute",action="store_true")
    a=cli.parse_args()
    if a.action=="matrix":
        rows=matrix()
        with (ROOT/"EXPERIMENT_MATRIX.csv").open("x",newline="") as f:
            writer=csv.DictWriter(f,rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
    elif a.action=="technical":
        technical()
    elif a.action=="preserve":
        preserve()
    else:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}",a.id):
            cli.error("Use a valid experiment ID")
        if a.action=="seal":
            seal_preflight(a.id,a.technical)
        else:
            campaign(ROOT/"evidence"/("aa-"+a.id),a.session,a.execute,a.technical)


if __name__=="__main__":
    main()
