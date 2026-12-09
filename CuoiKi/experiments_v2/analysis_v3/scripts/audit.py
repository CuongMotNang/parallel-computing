"""Read-only verification of sealed inputs and collection of process evidence."""
from collections import Counter
import csv
from datetime import datetime, timezone
from pathlib import Path
import statistics as st
import sys

sys.dont_write_bytecode=True
OUT=Path(__file__).resolve().parents[1]
BASE=OUT.parent
RID="20261209T021743Z-v3-combined-c26893a2"
RUN=BASE/"runs"/RID
FOLLOW=BASE/"tn06_reviews/20261209T031518Z"
REDESIGN=BASE/"tn06_redesign/evidence/pilot-review01"
NOISE=BASE/"tn06_noise_study/evidence/aa-noise01"
sys.path.insert(0,str(BASE/"scripts"))
import v3
from storage import digest, read_json, write_json, write_csv


def inventory(path):
    return {p.relative_to(path).as_posix():digest(p) for p in sorted(path.rglob("*")) if p.is_file()}


def check_hash_list(path):
    expected={}
    text=(path/"SHA256SUMS.txt").read_text()
    for line in text.splitlines():
        sha,key=line.split("  ",1)
        expected[key]=sha
    actual=inventory(path)
    actual.pop("SHA256SUMS.txt")
    assert actual==expected, f"Inventory mismatch: {path}"
    return len(actual)


def collection_audit():
    m=read_json(RUN/"manifest.json")
    found=v3.verify(RUN,m)
    assert len(found)==2142
    assert len(m["measures"])==1071
    assert len(list((RUN/"attempts").glob("*/*/*/started.json")))==2142
    rows=[]
    for block, schedule in enumerate(m["block_schedules"],1):
        for index,mid in enumerate(schedule,1):
            r=found[mid,block]
            c=m["measures"][mid]
            actual=r["data"]["actual"]
            guard=r["data"]["usage"]
            assert r["status"]=="accepted" and r["returncode"]==0 and actual==c["threads"]
            omp=r["effective_env"]
            assert (omp["OMP_WAIT_POLICY"],omp["OMP_PROC_BIND"],omp["OMP_PLACES"],omp["OMP_NUM_THREADS"])==(
                "PASSIVE",c["bind"],c["places"],str(actual))
            assert r["memory_before"]["swap_pages"]==r["memory_after"]["swap_pages"]
            assert guard["major_faults_timed"]==0 and r["process_elapsed_s"]<=1200
            rows.append(dict(run_id=RID,measure_id=mid,block_id=block,schedule_position=index,attempt_id=r["attempt_id"],
                             started_utc=r["started_utc"],finished_utc=r["finished_utc"],
                             seconds=r["process_elapsed_s"],team=actual,returncode=r["returncode"],
                             memory_available_bytes=r["memory_before"]["available"],swap_page_change=False,**guard))
    assert all(a["started_utc"]<=z["started_utc"] for a,z in zip(rows,rows[1:]))
    write_csv(OUT/"tables/process_audit.csv",rows[0].keys(),rows)
    tests={name:read_json(RUN/"tests"/(name+".json")) for name in ("legacy","extended")}
    files={"review01":check_hash_list(REDESIGN),"noise01":check_hash_list(NOISE),"followup":check_hash_list(FOLLOW)}
    other={}
    for rid in ("20261209T020637Z-v3-profiling-11c5fc35","20261209T031708Z-v3-profiling-19392f6c",
                "20261209T020122Z-v3-large-a0e09c94"):
        folder=BASE/"runs"/rid
        other[rid]=len(v3.verify(folder,read_json(folder/"manifest.json")))
    host=[]
    for session in (RUN/"sessions").iterdir():
        with (session/"windows-load.csv").open(encoding="utf-8-sig",newline="") as f:
            series=list(csv.DictReader(f))
        usage=[]
        for a,z in zip(series,series[1:]):
            idle=int(z["idle_100ns"])-int(a["idle_100ns"])
            total=sum(int(z[k])-int(a[k]) for k in ("kernel_100ns","user_100ns"))
            if total>0:
                usage.append(1-idle/total)
        host.append(dict(session=session.name,n_intervals=len(usage),min=min(usage),median=st.median(usage),max=max(usage),
                         before=read_json(session/"before.json"),after=read_json(session/"after.json"),
                         sampler=read_json(session/"telemetry-overhead.json")))
    write_json(OUT/"tables/audit.json",dict(run_id=RID,accepted=len(found),stdout_verified=True,coverage=read_json(RUN/"summary/coverage.json"),
               output_verified=tests,benchmark_attempts=len(rows),warmups=2*len(rows),manifest_sha256=digest(RUN/"manifest.json"),
               binaries=read_json(RUN/"build.json")["binary_sha256"],source_hashes=m["hashes"],compiler=m["compiler"],flags=m["flags"],
               matrix_sha256=m["seal"]["matrix_sha256"],protocol_sha256=m["seal"]["protocol_sha256"],
               runtime=m["runtime"],elapsed_s=sum(r["seconds"] for r in rows),max_rss_kib=max(r["peak_rss_kib"] for r in rows),
               min_ram_bytes=min(r["memory_available_bytes"] for r in rows),files_sealed_auxiliary=files,auxiliary_blocks=other,host=host,
               current_report_inventory=inventory(BASE.parent/"report")))


def final_audit():
    expected=read_json(FOLLOW/"combined-before-sha256.json")
    actual=inventory(RUN)
    assert len(actual)==8635 and actual==expected
    audit=read_json(OUT/"tables/audit.json")
    assert inventory(BASE.parent/"report")==audit["current_report_inventory"]
    reviewed=BASE/"analysis_v3_review"/"tables"/"audit.json"
    if reviewed.is_file():
        assert audit["current_report_inventory"]==read_json(reviewed)["current_report_inventory"]
    receipt=dict(run_id=RID,files=len(actual),hashes_match=True,coursework_report_files=len(audit["current_report_inventory"]),
                 coursework_report_hashes_match=True,verified_utc=datetime.now(timezone.utc).isoformat(),
                 coursework_report_compared_with_review_snapshot=reviewed.is_file(),
                 expected_inventory_sha256=digest(FOLLOW/"combined-before-sha256.json"))
    write_json(OUT/"tables/preservation.json",receipt)
    print(receipt,flush=True)


if __name__=="__main__":
    if sys.argv[1:]==["--final"]:
        final_audit()
    else:
        collection_audit()
