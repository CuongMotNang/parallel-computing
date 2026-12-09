"""Export fixed report values and their evidence map from reviewed V3 artifacts."""

import csv
import json
from collections import Counter
from functools import cache
from pathlib import Path
from statistics import median

REPORT = Path(__file__).resolve().parents[1]
ROOT = REPORT.parent
A = "experiments_v2/analysis_v3/"
T = A + "tables/"
R = "experiments_v2/runs/20261209T021743Z-v3-combined-c26893a2/"
MATRIX = R + "protocol/FINAL_EXPERIMENT_MATRIX_V3.csv"
RATIO = T + "matched_ratios.csv"
FIGURES = dict(zip(
    ("TN02_size", "TN03_strong", "TN03_efficiency", "TN04_weak", "TN05_evolution", "TN05_ablation",
     "TN07_tile_barriers", "TN08_copy", "TN09_affinity", "TN10_fused_par3_heatmap", "TN10_compaction", "stability"),
    ("size", "strong", "eff", "weak", "evolution", "ablation", "tile", "copy", "bind", "fusion", "retention", "stability")))
LABEL = dict(seq="Seq", copy="Copy", blocked="Blocked", blocked_opt="Blocked-opt",
             omp_scan="omp scan", hillis_steele="Hillis--Steele", blelloch="Blelloch")

definitions = {}
evidence = []


@cache
def rows(path):
    with (ROOT / path).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def receipt(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8-sig"))


def select(data, **fields):
    return [r for r in data if all(r[k] == str(v) for k, v in fields.items())]


def only(data, **fields):
    row, = select(data, **fields)
    return row


def num(x, digits=3):
    return f"{float(x):.{digits}f}".replace(".", "{,}")


def integer(x):
    return f"{int(x):,}".replace(",", r"\,")


def math(s):
    return "$" + str(s) + "$"


def power(n):
    n = int(n)
    assert n and n & (n - 1) == 0
    return math(f"2^{{{n.bit_length()-1}}}")


def pair(r, key, factor=1):
    return math(" / ".join(num(float(r[f"{key}{b}"]) * factor) for b in (1, 2)))


def cite(section, key, value, source, selection):
    assert all((ROOT / path).is_file() for path in source.split(" | ")), source
    evidence.append((section, key, value, source, selection))


def value(key, x, source, selection, section, fmt=integer):
    assert key not in definitions
    definitions[key] = fmt(x)
    cite(section, key, definitions[key].replace("{,}", ",").replace(r"\,", "."), source, selection)


def table(key, section, entries, source, selections):
    definitions[key] = "\n".join(" & ".join(map(str, row)) + r" \\" for row in entries)
    for index, (row, selection) in enumerate(zip(entries, selections, strict=True), 1):
        cite(section, f"{key}[{index}]", " | ".join(map(str, row)).replace("{,}", ","), source, selection)


def count(data, col):
    return sum(r[col] == "True" for r in data)


def pooled(data):
    return median(float(r["Sp"]) for r in data)


def coverage():
    audit_path = T + "audit.json"
    review_path = T + "final_review_checks.json"
    audit, review = receipt(audit_path), receipt(review_path)
    data = rows(MATRIX)
    campaign = receipt(R + "manifest.json")
    excluded = select(data, tn="TN06")
    assert campaign["scope"] == "combined" and len(campaign["measures"]) == 1071
    assert len(excluded) == 15 and not ({r["measure_id"] for r in excluded} & campaign["measures"].keys())
    assert review["missing_baselines"] == 0 and len(rows(RATIO)) == review["verified_baselines"]
    for k in ("independent_sources", "blocks", "reps", "logical_configurations", "aliases",
              "high_gap", "verified_baselines", "missing_baselines", "excluded_wrong_B_self_exports"):
        value(k, review[k], review_path, k, "Ch. 5 / Ch. 6 / Phụ lục B / Tóm tắt")
    for key, n in (("all_sources", len({r["measure_id"] for r in data})), ("all_logical", len(data)), ("tn06_excluded", len(excluded))):
        value(key, n, MATRIX + " | " + R + "manifest.json", "Ma trận đầy đủ; TN06 ngoài scope Combined", "Ch. 5")
    for suite in ("legacy", "extended"):
        item = audit["output_verified"][suite]
        assert item["passed"]
        value(suite, item["summary"].split("/")[1].split()[0], audit_path, f"output_verified.{suite}.summary", "TN01 / Ch. 6")
    value("warmups", audit["warmups"], audit_path, "warmups", "Môi trường và giao thức")
    by = rows(T + "coverage_by_TN.csv")
    table("coverage", "Phụ lục B", [[r[k] for k in ("tn","logical","own_sources","alias_rows","distinct_sources")]
                                    for r in by], T + "coverage_by_TN.csv", [f"tn={r['tn']}" for r in by])


def scalability():
    contrast = [("TN02 / Seq", "TN02", "seq"), ("TN03 / Seq", "TN03", "seq"),
                ("TN03 / self", "TN03", "self"), ("TN04 / weak", "TN04", "weak")]
    output = []
    for name, tn, metric in contrast:
        data = [r for r in select(rows(RATIO), tn=tn, metric=metric) if int(r["p"]) > 1]
        below = sum(float(r["Sp"]) < 1 for r in data)
        output.append([name, len(data), math(num(pooled(data))), below, count(data,"robust_faster"), count(data,"robust_slower")])
        if (tn, metric) in (("TN03","self"),("TN04","weak")):
            for k, n in (("below", below), ("total", len(data))):
                value(tn.lower()+"_"+k, n, RATIO, f"{tn}; {metric}; p>1; {k}", "Ch. 6")
    table("scaling", "TN02–TN04", output, RATIO, [f"{tn}; metric={m}; p>1" for _,tn,m in contrast])
    size_example = only(rows(RATIO), tn="TN02", metric="seq", algo="blocked", n=2**25, p=12)
    assert size_example["robust_faster"] == "True"
    for key, field in (("size_example_bone", "S1"), ("size_example_btwo", "S2")):
        value(key, size_example[field], RATIO, f"config_id={size_example['config_id']}; seq; {field}", "TN02", num)
    strong_example = only(rows(RATIO), tn="TN03", metric="self", algo="omp_scan", n=2**23, p=4)
    value("strong_example", strong_example["Sp"], RATIO, f"config_id={strong_example['config_id']}; self; Sp", "TN03", num)
    path = T + "tn02_strict_win_regions.csv"
    wins = [r for r in rows(path) if int(r["strict_wins"])]
    table("crossovers", "TN02", [[LABEL[r["algo"]], r["p"], r["tested_powers_won"].replace("|", ", ")] for r in wins], path,
          [f"algo={r['algo']}; p={r['p']}; tested_powers_won" for r in wins])
    path = T + "weak_scaling.csv"
    weak = select(rows(path), p=16, per_thread=2**20)
    table("weak_detail", "Phụ lục B", [[LABEL[r["algo"]], pair(r,"S",100), pair(r,"aggregate_scaling")] for r in weak],
          path, [f"per_thread=1048576; p=16; algo={r['algo']}; S1/S2, aggregate_scaling1/2" for r in weak])
    files = [T + name for name in ("tn02_tn03_efficiency.csv","scaling_plateau.csv","tn03_thread_penalties.csv")]
    plateau = select(rows(files[1]), n=2**26)
    detail = []
    for r in plateau:
        a = r["algo"]
        ef = select(rows(files[0]), algo=a, tn="TN03", p=16, n=2**26)
        step = only(rows(files[2]), algo=a, p=16, baseline_p=14, n=2**26)
        detail.append([LABEL[a], pair(only(ef, metric="self"),"E",100), pair(only(ef, metric="seq"),"E",100),
                       r["first_p_near_best_both"], pair(step,"time_increase",100)])
    table("strong_detail", "TN03", detail, " | ".join(files),
          [f"n=67108864; algo={r['algo']}; E1/E2 p=16; plateau; time_increase 14→16" for r in plateau])


def optimizations():
    steps = [
        ("V1 / V0", "step_v1_tiling"), ("V2 / V1", "step_v2_padding"), ("V3 / V2", "step_v3_pragma"),
        ("V4 / V3", "step_v4_private_offsets"), ("V5 / V4", "step_v5_double_buffer"),
        ("V5 / bỏ tiling", "drop_tiling"), ("V5 / bỏ padding", "drop_padding"), ("V5 / bỏ pragma", "drop_pragma"),
        ("V5 / bỏ offset riêng", "drop_private_offsets"), ("V5 / bỏ đệm kép", "drop_double_buffer"),
        ("V5 / Blocked gốc", "v5_vs_v0"), ("V5 / Blocked-opt gốc", "v5_vs_original"),
    ]
    output = []
    for label, metric in steps:
        data = select(rows(RATIO), tn="TN05", metric=metric)
        assert len(data) == 9
        value(metric, pooled(data), RATIO, f"TN05; metric={metric}; median(Sp) qua 9 tọa độ", "TN05 / Ch. 6", num)
        output.append([label, r"\(\vthree{"+metric+r"}\)", count(data,"robust_faster"),
                       count(data,"robust_slower"), count(data,"sign_flip")])
    table("optimization", "TN05", output, RATIO, [f"TN05; metric={m}; median Sp, thắng/thua chắc, đổi hướng" for _,m in steps])


def tile_and_affinity():
    path = T + "tn07_tile_work.csv"
    tiles = rows(path)
    assert len(tiles) == 180
    off = [r for r in tiles if r["B"] != r["baseline_B"]]
    for key, x in (("tile_total",len(tiles)),("tile_offdefault",len(off)),("tile_win",count(off,"robust_faster")),
                   ("tile_loss",count(off,"robust_slower"))):
        value(key, x, path, "toàn lưới hoặc B khác baseline_B", "TN07 / Ch. 6")
    samples = [only(tiles,n=n,p=16,B=b) for n,b in ((2**20,524288),(2**26,512),(2**26,32768),(2**26,524288))]
    table("tiles", "TN07", [[power(r["n"]), math(integer(r["B"])), math(integer(r["K"])), r["last_tile_active_threads"],
                             pair(r,"median_ms"), pair(r,"S")] for r in samples], path,
          [f"measure_id={r['measure_id']}; p=16; B={r['B']}; K, last_tile_active_threads, median_ms, S1/S2" for r in samples])
    path = T + "bandwidth.csv"
    bw = select(rows(path), n=2**26, block_id="pooled")
    peaks = [max(select(bw,algo=a),key=lambda r:float(r["effective_GB_s"])) for a in ("seq","copy","blocked","blocked_opt")]
    table("bandwidth", "TN08", [[LABEL[r["algo"]], r["threads"], math(num(r["effective_GB_s"])),
                                 math(num(r["copy_fraction"]))] for r in peaks], path,
          [f"n=67108864; block_id=pooled; max effective_GB_s theo p; measure_id={r['measure_id']}" for r in peaks])
    bind = select(rows(RATIO),tn="TN09",metric="bind_false")
    for key, x in (("bind_total",len(bind)),("bind_win",count(bind,"robust_faster")),("bind_flip",count(bind,"sign_flip"))):
        value(key, x, RATIO, "TN09; bind_false; close/spread cùng n,p,measurement block", "TN09")


def compaction_and_stability():
    path = T + "tn10_fused_par3_groups.csv"
    group = only(rows(path),group="all")
    for key in ("coordinates","both_blocks_faster","robust_faster","median","minimum","maximum","iqr"):
        value("fused_"+key, group[key], path, f"group=all; {key}", "TN10 / Ch. 6 / Tóm tắt",
              integer if key in ("coordinates","both_blocks_faster","robust_faster") else num)
    grid = rows(T + "tn10_fused_par3_grid.csv")
    assert len(grid) == int(group["coordinates"]) and count(grid,"robust_faster") == int(group["robust_faster"])
    path = T + "tn10_absolute_vs_seq.csv"
    comp = rows(path)
    output = []
    for name in ("fused","par3"):
        r = select(comp,algo=name)
        value(name+"_seq_win",count(r,"robust_faster"),path,f"algo={name}; robust_faster=True","TN10 / Ch. 6 / Tóm tắt")
        output.append([name.capitalize(),len(r),math(num(pooled(r))),count(r,"faster_both"),
                       count(r,"robust_faster"),count(r,"robust_slower"),count(r,"sign_flip")])
    table("comp_seq", "TN10", output, path, ["algo=fused; toàn lưới", "algo=par3; toàn lưới"])
    sample = select(comp,n=2**26,p=16)
    output = []
    for r in sorted(select(sample,algo="fused"),key=lambda r:int(r["retention"])):
        par3 = only(sample,algo="par3",retention=r["retention"])
        assert r["baseline_measure_id"] == par3["baseline_measure_id"]
        output.append([r["retention"],pair(r,"seq_ms"),pair(r,"algo_ms"),pair(par3,"algo_ms"),pair(r,"S"),pair(par3,"S")])
    table("comp_time", "Phụ lục B", output, path,
          [f"n=67108864; p=16; retention={r[0]}; baseline Seq; *_ms1/2 và S1/S2" for r in output])
    path = T + "sensitivity.csv"
    for metric, key in (("fused_vs_par3","fusion"),("v5_vs_original","original")):
        r = only(rows(path),metric=metric,scope="gap_and_cv")
        value(key+"_quality_n",r["N"],path,f"{metric}; gap_and_cv; N","Độ bất định")
        value(key+"_quality_sp",r["Sp_median"],path,f"{metric}; gap_and_cv; Sp_median","Độ bất định",num)
    path = T + "source_pairs.csv"
    data = rows(path)
    classes = Counter((float(r["gap"]) > .25, max(float(r["cv1"]),float(r["cv2"])) > .2) for r in data)
    order = [(False,False),(False,True),(True,False),(True,True)]
    assert len(data) == len({r["measure_id"] for r in data}) == 1071
    assert [classes[k] for k in order] == [772,99,157,43]
    table("quality", "Độ bất định", [[label,classes[key]] for key,label in zip(order,(
        "Đạt cả Gap và CV","Chỉ trượt CV","Chỉ trượt Gap","Trượt cả hai"))], path,
        [f"gap>0.25={g}; max(cv1,cv2)>0.20={c}" for g,c in order])
    for key,x in (("pass_gap",classes[False,False]+classes[False,True]),("pass_quality",classes[False,False])):
        value(key,100*x/len(data),path,f"{x}/{len(data)} nguồn","Độ bất định / Ch. 6",lambda x:num(x,2))


def main():
    coverage()
    scalability()
    optimizations()
    tile_and_affinity()
    compaction_and_stability()
    cite("Môi trường / Thiết kế","Cấu hình và giao thức","compiler, runtime, vCPU, lịch, p/n/B, seed, warm-up, guard",
         " | ".join((R+"manifest.json",R+"build.json",R+"protocol/EXPERIMENT_PROTOCOL_V3.md",MATRIX)),
         "runtime, build, seal, các chiều CSV của từng TN")
    actual_session, = sorted((ROOT/R/"sessions").glob("*/before.json"))
    build_log = receipt(R+"build.json")["log"]
    cite("Bảng môi trường","Hệ điều hành, CPU, RAM, libgomp và cờ build","Windows/WSL2; 12 nhân, 16 luồng và 16 GiB danh định; 7,57 GiB guest",
         " | ".join(("report/generated/v3_host_inventory.json", actual_session.relative_to(ROOT).as_posix(), R+"logs/"+build_log)),
         "CIM được đọc lúc cập nhật; guest memory.bytes.MemTotal/2^30; effective flags trong build log")
    for section, key, files, selector in (
        ("TN01","Input và phạm vi timer",["bench.c","kernels.c"],"mix64; compact_input; validate_output"),
        ("TN05","Cơ chế và SIMD",["kernels.c","tiled.inc"],"bản đồ worker; nhánh compile; các barrier"),
        ("TN10","Driver compaction",["compaction.c"],"Ánh xạ Seq/Par3/Fused vào implementation gốc")
    ):
        cite(section,key,selector," | ".join(R+"source/experiments_v2/src/"+name for name in files),selector)
    cite("TN05","SIMD","vpaddq YMM ở V5 và no_simd_pragma",T+"assembly_checks.csv","has_ymm_reduce")
    cite("TN06","Gate","Chưa nghiệm thu; chưa đo 15 cấu hình chính thức",A+"TN06_FINAL_STUDY.md","Kết luận và đối chứng")
    cite("TN07","Barrier","K explicit và một join",R+"source/src/scan.c","scan_blocked_opt")
    cite("TN10","Mô hình logic","Đọc/ghi dẫn đến 8(6n+3k) và 8(2n+k) hoặc 8(2n+2k)",
         R+"source/src/compact.c | "+R+"source/src/scan.c","compact_* và scan_blocked_opt; đếm theo source, không phải DRAM")
    cite("TN07","Tỷ lệ legacy loại trừ","Các tỷ lệ self lệch B không được dùng",T+"legacy_baseline_exceptions.csv","action=do_not_use")
    for name,label in FIGURES.items():
        cite("fig:v3-"+label,name,"PDF vector",A+f"figures/{name}.pdf","Bản sao SHA-256 trùng artifact")

    output = ["% Sinh từ dữ liệu V3 bằng build_v3_tables.py."]
    for key,data in definitions.items():
        output.append(r"\expandafter\def\csname vthree:"+key+r"\endcsname{"+data+"}")
    output.append(r"\newcommand{\vthree}[1]{\csname vthree:#1\endcsname}")
    (REPORT/"generated/v3_results.tex").write_text("\n".join(output)+"\n",encoding="utf-8")
    with (ROOT/"REPORT_EVIDENCE_MAP.csv").open("w",encoding="utf-8-sig",newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("report_location","result_or_label","report_value","artifact_path","selector_or_method"))
        writer.writerows(evidence)


if __name__ == "__main__":
    main()
