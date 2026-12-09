"""One read-only-input entry point for audit, derivation, reports, figures and SHA-256 manifests."""
import argparse
import csv
import hashlib
import re
import subprocess
import sys
from pathlib import Path

OUT=Path(__file__).resolve().parents[1]
SCRIPTS=OUT/"scripts"
REPORTS=[
    "README","EXECUTIVE_SUMMARY","DATA_INTEGRITY_AUDIT","FULL_ANALYSIS_REPORT","PER_EXPERIMENT_ANALYSIS",
    "ALGORITHM_COMPARISON","OPTIMIZATION_ANALYSIS","STABILITY_ANALYSIS","RESEARCH_FINDINGS",
    "TN06_FINAL_STUDY","THREATS_TO_VALIDITY","REPORT_UPDATE_PLAN",
]
FINAL_REPORTS={"FINAL_REVIEW_REPORT","FINAL_ACCEPTANCE_CHECKLIST","FINAL_RESULTS_SUMMARY","ANALYSIS_CHANGELOG"}
UPDATED_REPORTS=set(REPORTS)-{"TN06_FINAL_STUDY"}
SUPPLEMENT={"comparison_examples","compaction_retention","timing_windows","high_gap_sources","assembly_checks","current_report_inventory"}
REVIEW_TABLES={"final_baseline_audit","final_review_checks","gap_cv_classes","tn02_strict_win_regions",
               "tn02_tn03_efficiency","tn03_thread_penalties","tn05_versions","tn07_tile_work",
               "tn10_absolute_vs_seq","tn10_fused_par3_grid","tn10_fused_par3_groups"}
DERIVATION=("derive.py","supplement.py","review_metrics.py","figures.py","reports.py","final_reports.py")


def run(script,*args):
    subprocess.run([sys.executable,"-B",str(SCRIPTS/script),*args],cwd=OUT,check=True)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def figure_checks():
    figures=OUT/"figures"
    pngs={path.stem for path in figures.glob("*.png")}
    pdfs={path.stem for path in figures.glob("*.pdf")}
    assert len(pngs)==14 and pdfs==pngs-{"TN06_noise"}
    for stem in sorted(pdfs):
        path=figures/f"{stem}.pdf"
        info=subprocess.check_output(["pdfinfo",str(path)],text=True)
        assert re.search(r"^Pages:\s+1\s*$",info,re.M),path
        images=subprocess.check_output(["pdfimages","-list",str(path)],text=True)
        assert len(images.strip().splitlines())==2,f"Raster image embedded in {path.name}"
    print(f"Verified {len(pdfs)} one-page vector PDFs.",flush=True)


def derived_hashes():
    files=list(OUT.glob("*.md"))+list((OUT/"tables").glob("*.csv"))+list((OUT/"figures").glob("*"))
    files.extend([OUT/"tables"/"final_review_checks.json"])
    return {path:sha(path) for path in files if path.is_file()}


def manifest():
    manifest_path=OUT/"ARTIFACT_MANIFEST.csv"
    if not manifest_path.exists():
        manifest_path.touch()
    files=[p for p in sorted(OUT.rglob("*")) if p.is_file() and p!=manifest_path and "__pycache__" not in p.parts]
    assert all((OUT/f"{name}.md").is_file() for name in set(REPORTS)|FINAL_REPORTS)
    rows=[]
    for path in files:
        rel=path.relative_to(OUT).as_posix()
        if rel.startswith("scripts/"):
            kind,script,sources="script","",""
        elif rel.startswith("figures/"):
            kind,script,sources="figure","scripts/figures.py","derived tables in tables/"
        elif rel.startswith("tables/"):
            if path.stem in ("audit","process_audit","preservation"):
                script="scripts/audit.py"+(" --final" if path.stem=="preservation" else "")
                sources="Combined manifest, attempts, old SHA-256 inventory and auxiliary archives"
            elif path.stem in REVIEW_TABLES:
                script="scripts/review_metrics.py"
                sources="Combined raw and sealed matrix; source_pairs and matched derived ratios"
            elif path.stem.startswith("tn06_") or path.stem in SUPPLEMENT:
                script="scripts/supplement.py"
                sources="TN06 evidence, Combined assembly and derived tables, or current report PDF"
            else:
                script="scripts/derive.py"
                sources="Combined raw, protocol matrix and legacy exports for baseline audit"
            kind="table" if path.suffix==".csv" else "receipt"
        else:
            kind,script,sources="report","scripts/reports.py","tables/ and cited sealed sources"
            if path.stem in FINAL_REPORTS:
                script="scripts/final_reports.py"
            elif path.stem in UPDATED_REPORTS:
                script+=" + scripts/final_reports.py"
            for target in re.findall(r"\]\(([^()]+)\)",path.read_text(encoding="utf-8")):
                if target.startswith(("https://","http://","#")):
                    continue
                if not (path.parent/target.split("#",1)[0]).exists():
                    raise ValueError(f"Broken artifact link in {path.name}: {target}")
        count=""
        if path.suffix==".csv":
            with path.open(newline="",encoding="utf-8") as f:
                count=sum(1 for _ in csv.DictReader(f))
        rows.append(dict(path=rel,kind=kind,rows=count,sha256=sha(path),bytes=path.stat().st_size,rebuild=script,inputs=sources))
    with manifest_path.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    assert all(sha(OUT/r["path"])==r["sha256"] for r in rows)
    print(f"Verified {len(rows)} artifact hashes and local report links.",flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--reuse-audit",action="store_true",help="Reuse a previously verified process audit for the immutable run")
    cli.add_argument("--check-rebuild",action="store_true",help="Rebuild the derived artifacts twice and compare SHA-256")
    args=cli.parse_args()
    if not args.reuse_audit:
        run("audit.py")
    for script in DERIVATION:
        run(script)
    if args.check_rebuild:
        first=derived_hashes()
        for script in DERIVATION:
            run(script)
        rebuilt=derived_hashes()
        assert first==rebuilt,[p.name for p in first.keys()|rebuilt.keys() if first.get(p)!=rebuilt.get(p)]
        print(f"Reproduced {len(first)} derived artifacts byte-for-byte.",flush=True)
    figure_checks()
    run("audit.py","--final")
    manifest()
