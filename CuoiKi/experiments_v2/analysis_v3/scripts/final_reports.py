"""Generate the final review and supporting analysis from verified tables."""
import json
from statistics import median

from reports import OUT, RID, SRC, TABLES, comparisons, count, csv, f, n2, out, p, plot, table


BLOCKS=(1,2)


def append(name, section):
    path=OUT/f"{name}.md"
    out(name,path.read_text(encoding="utf-8").rstrip()+"\n\n"+section.strip())


def pair(row, key, fmt=f):
    return " / ".join(fmt(row[f"{key}{b}"]) for b in BLOCKS)


def outcome(rows):
    return [len(rows),f(median(float(r["Sp"]) for r in rows)),count(rows,"faster_both"),
            count(rows,"robust_faster"),count(rows,"robust_slower"),count(rows,"sign_flip")]


def compaction():
    groups=csv("tn10_fused_par3_groups")
    grid=csv("tn10_fused_par3_grid")
    absolute=csv("tn10_absolute_vs_seq")
    lo=min(grid,key=lambda r:float(r["Sp"]))
    hi=max(grid,key=lambda r:float(r["Sp"]))
    effects=table(["Nhóm","N","Min ×","Q1 ×","Median ×","Q3 ×","IQR ×","Max ×","Nhanh chắc"],
        [[{"all":"Toàn lưới","n":f"n={n2(r['n'])}" if r["n"] else "",
           "p":f"p={r['p']}","retention":f"Giữ {r['retention']}%"}[r["group"]],
          r["coordinates"],*[f(r[k]) for k in ("minimum","q1","median","q3","iqr","maximum")],r["robust_faster"]]
         for r in groups if r["group"] in ("all","n","p","retention")])
    seq_results=table(["Target","N","Median pooled ×","Nhanh cả hai","Nhanh chắc","Chậm chắc","Đổi hướng"],
        [[a,*outcome([r for r in absolute if r["algo"]==a])] for a in ("fused","par3")])
    sample={(r["algo"],int(r["retention"])):r for r in absolute if r["n"]=="67108864" and r["p"]=="16"}
    timings=table(["Giữ","Seq ms B1/B2","Fused ms B1/B2","Par3 ms B1/B2","Fused vs Seq ×","Par3 vs Seq ×"],
        [[f"{ret}%",pair(sample["fused",ret],"seq_ms"),pair(sample["fused",ret],"algo_ms"),
          pair(sample["par3",ret],"algo_ms"),pair(sample["fused",ret],"S"),pair(sample["par3",ret],"S")]
         for ret in (0,10,25,50,75,100)])
    append("PER_EXPERIMENT_ANALYSIS",f"""
## TN10 · Mức cải thiện và thời gian tuyệt đối theo retention

Đơn vị so sánh là một tọa độ (n, p, retention), khớp baseline theo measurement block. Mỗi tọa độ cho một tỷ lệ pooled, tính từ hai median của 20 rep cho từng kernel. Hai median block cùng có lợi cho Fused ở 108/108 tọa độ. 76 tọa độ qua kiểm tra chất lượng, tách median chéo block và tách IQR trong từng block. Mức thấp nhất tại n={n2(lo['n'])}, p={lo['p']}, giữ {lo['retention']}% và mức cao nhất tại n={n2(hi['n'])}, p={hi['p']}, giữ {hi['retention']}%. IQR trong bảng là Q3−Q1 **giữa các tỷ lệ theo tọa độ**. IQR trên đường thời gian dùng các rep của từng measurement block. [108 cặp và attempt](tables/tn10_fused_par3_grid.csv) · [Nhóm một và hai chiều](tables/tn10_fused_par3_groups.csv).

{effects}

Ở mức gộp theo retention, median lợi thế thấp nhất tại 50% (1,446×) và cao nhất tại 100% (2,500×). Nhóm 100% cũng có IQR nhỏ nhất theo retention (0,443×). Theo p, median tăng từ 1,565× ở p=1 lên 2,443× ở p=16, song p=4 chỉ có 6/18 thắng chắc. Chênh lệch về tỷ lệ và độ chắc cần đọc riêng. Mỗi nhóm retention trộn n và p đã đo, vì vậy dùng heatmap để kiểm tra điều kiện của xu hướng. [Thống kê nhóm](tables/tn10_fused_par3_groups.csv).

{plot("TN10_fused_par3_heatmap","T(Par3)/T(Fused) pooled, dấu sao đánh dấu lợi thế bảo thủ")}

Khi so với Seq compaction p=1 và khóa cùng n, retention, mẫu số là 108 tọa độ cho **mỗi** thuật toán, gồm cả p=1 của kernel song song. [Từng đối chiếu cùng baseline Seq](tables/tn10_absolute_vs_seq.csv).

{seq_results}

Tại n=2^26, p=16, các cặp số đọc theo thứ tự block 1 / block 2. Retention thay cả thời gian Seq ở tử số và thời gian target ở mẫu số. Độ dốc của speedup vì vậy không cho biết kernel chậm đi bao nhiêu. Số lần ghi phụ thuộc số phần tử giữ lại. Hành vi dự đoán nhánh còn phụ thuộc phân bố đầu vào, vectorization và codegen. V3 không đo branch misses. [Thời gian tuyệt đối mọi tọa độ](tables/tn10_absolute_vs_seq.csv) · [PDF với ba kích thước](figures/TN10_compaction.pdf).

{timings}

Ví dụ, từ giữ 0% sang 50%, pooled Fused tăng từ {f(sample["fused",0]["algo_msp"])} ms lên {f(sample["fused",50]["algo_msp"])} ms. Seq tăng từ {f(sample["fused",0]["seq_msp"])} ms lên {f(sample["fused",50]["seq_msp"])} ms. Fused mất thêm thời gian tuyệt đối nhưng speedup tăng từ {f(sample["fused",0]["Sp"])}× lên {f(sample["fused",50]["Sp"])}× vì Seq tăng mạnh hơn. Cần giữ cả hai đại lượng khi diễn giải hiệu ứng retention. [Medians trực tiếp và tỷ lệ](tables/tn10_absolute_vs_seq.csv).
""")
    append("ALGORITHM_COMPARISON",f"""
## TN10 · Công việc và truy cập dữ liệu trong Par3 và Fused

Par3 tạo `flag[n]`, chạy inclusive scan Blocked-opt lên `flag` để tạo `pos[n]`, rồi dùng cả hai để scatter qua ba vùng parallel. Hai mảng int64 phụ chiếm 16n byte. Fused dùng một vùng parallel và hai buffer đã padding cho số đếm từng thread. Mỗi tile đồng bộ sau đếm, đọc số đếm để tính offset cục bộ, rồi đánh giá lại predicate khi ghi. Fused bỏ hai mảng phụ cùng lượt ghi/đọc trung gian của chúng. `single` ghi `kept` ở cuối vùng, tách khỏi barrier theo tile. [Compaction source]({SRC}/src/compact.c) · [Blocked-opt source]({SRC}/src/scan.c).

Với k phần tử giữ lại, một mô hình đếm truy cập **theo source** cho Par3 xấp xỉ 8(6n+3k) byte. Các hạng là 2n cho tạo flag, 3n cho hai lượt đọc flag và một lượt ghi pos trong scan, n+3k cho scatter. Fused có 8(2n+k) byte nếu tái sử dụng giá trị đầu vào ở lượt ghi, hoặc 8(2n+2k) nếu đếm thêm biểu thức `in[i]` ở mỗi lệnh ghi. Mô hình bỏ qua metadata, truy cập số đếm và truy cập đơn lẻ như `pos[n−1]`. Cache, write-allocate và codegen có thể làm mô hình logic khác lượng DRAM thực tế. [Timing theo retention](tables/tn10_absolute_vs_seq.csv).
""")


def optimization():
    metrics=[("step_v1_tiling","V1 / V0"),("step_v2_padding","V2 / V1"),("step_v3_pragma","V3 / V2"),
             ("step_v4_private_offsets","V4 / V3"),("step_v5_double_buffer","V5 / V4"),
             ("drop_private_offsets","V5 vs bỏ private offsets"),("drop_double_buffer","V5 vs bỏ double buffer"),
             ("v5_vs_v0","V5 vs Blocked gốc"),("v5_vs_original","V5 vs Blocked-opt gốc")]
    steps=table(["Target so baseline","N","Median pooled ×","Nhanh cả hai","Nhanh chắc","Chậm chắc","Đổi hướng"],
        [[label,*outcome(comparisons("TN05",m))] for m,label in metrics])
    append("OPTIMIZATION_ANALYSIS",f"""
## TN05 · Tiến hóa phiên bản và tương tác giữa các kỹ thuật

{plot("TN05_evolution","Thời gian V0–V5 ở chín tọa độ, hai measurement block và IQR")}

So sánh liên tiếp dùng phiên bản tiền nhiệm. Ablation dùng V5 làm target và bản bỏ một kỹ thuật làm baseline. So với implementation gốc giữ n, p và B tương thích, với V0 ánh xạ đúng về Blocked gốc. `no_double_buffer` cùng worker và nguồn với V4, nên hai hàng tương ứng là cùng bằng chứng. [Median và IQR từng phiên bản](tables/tn05_versions.csv) · [Baseline và tỷ lệ từng tọa độ](tables/matched_ratios.csv) · [Alias](tables/alias_map.csv).

{steps}

V4 dùng private offsets nên bỏ pha chia sẻ offset qua `single`, nhưng buffer đơn còn cần đồng bộ trước khi tile sau ghi đè partial sums. V5 đổi phiên hai buffer và bỏ điểm đồng bộ tái sử dụng, giữ barrier công bố partial sums mỗi tile. Khi bỏ private offsets khỏi V5, `single` gom offset cho team và thêm barrier ngầm. Private offsets đổi phần tính của một thread thành tổng số lần đọc/cộng O(p²) mỗi tile trên cả team để giảm phụ thuộc đồng bộ. V4/V3 gần 1× và thường đổi hướng. Hiệu quả offsets rõ hơn khi đối chứng trên nền có double buffer. V5/V4 đo thêm double buffer sau khi đã có private offsets. Các thay đổi tương tác qua số tile, thời gian chờ và truy cập scratch. Mỗi ablation có baseline riêng, nên cộng các tỷ lệ sẽ đếm chồng tác động. [Các cờ worker]({SRC}/experiments_v2/src/kernels.c) · [Thân worker]({SRC}/experiments_v2/src/tiled.inc).

`no_simd_pragma` bỏ chỉ thị OpenMP SIMD trong loop reduction. Vectorizer GCC vẫn hoạt động với các cờ tối ưu đã niêm phong. Trong build GCC 15.2, cả hai worker có `vpaddq` trên thanh ghi YMM ở reduction. Bằng chứng tĩnh xác nhận có vector code, chưa xác định tỷ lệ SIMD động hay chi phí mỗi pha. Scan có carry liên tiếp vẫn là vòng lặp phụ thuộc. Vì vậy phép đo đánh giá tác động bỏ pragma trong build này. So V5 với Blocked-opt gốc cho median theo lưới dưới 1×, một lợi thế chắc và bốn cặp đổi hướng. [Đối chứng assembly](tables/assembly_checks.csv) · [Cờ compiler và binary](tables/audit.json).
""")


def scalability():
    wins=table(["Thuật toán","p","Số n nhanh chắc / đã đo","Số mũ log₂(n) xác nhận"],
        [[r["algo"],r["p"],f"{r['strict_wins']}/{r['tested']}",r["tested_powers_won"].replace("|",", ")]
         for r in csv("tn02_strict_win_regions") if int(r["strict_wins"])])
    sample=[r for r in csv("tn02_tn03_efficiency") if r["tn"]=="TN03" and r["n"]=="67108864" and r["p"]=="16"]
    seq={r["algo"]:r for r in sample if r["metric"]=="seq"}
    self_rows={r["algo"]:r for r in sample if r["metric"]=="self"}
    plateau={r["algo"]:r["first_p_near_best_both"] for r in csv("scaling_plateau") if r["n"]=="67108864"}
    macros=table(["Thuật toán","E self B1/B2","E vs Seq B1/B2","p nhỏ nhất gần min cả hai block"],
        [[a,pair(self_rows[a],"E",p),pair(seq[a],"E",p),plateau[a]] for a in sorted(self_rows)])
    penalties=[r for r in csv("tn03_thread_penalties") if r["n"]=="67108864" and r["p"]=="16"]
    jumps=table(["Thuật toán","Bước p","ΔT B1","ΔT B2"],
        [[r["algo"],f"{r['baseline_p']} → {r['p']}",p(r["time_increase1"]),p(r["time_increase2"])] for r in penalties])
    weak=[r for r in csv("weak_scaling") if r["p"]=="16" and r["per_thread"]=="1048576"]
    totals=table(["Thuật toán","Weak efficiency B1/B2","Aggregate throughput scaling B1/B2 ×"],
        [[r["algo"],pair(r,"S",p),pair(r,"aggregate_scaling")] for r in weak])
    append("ALGORITHM_COMPARISON",f"""
## TN02–TN04 · Hai baseline, miền thắng và bão hòa

`S_self=T_alg(n,1)/T_alg(n,p)` đo khả năng mở rộng của cùng implementation. `S_Seq=T_Seq(n)/T_alg(n,p)` trả lời có vượt Seq hay không. Cả hai dùng `E=S/p` và phải đọc cùng nhãn baseline. Thời gian omp scan bao gồm scratch runtime của GCC theo scope đã niêm phong. Tỷ lệ dưới 1 là chạy chậm hơn baseline. Speedup là tỷ số dương. [Efficiency mọi n và p](tables/tn02_tn03_efficiency.csv) · [Scope và baseline](DATA_INTEGRITY_AUDIT.md).

Ở TN02, chỉ các dòng sau có ít nhất một n nhanh chắc so Seq. Dãy số mũ liên tiếp chỉ nói về các điểm đã đo. Khoảng đứt quãng không cho phép nội suy ngưỡng thắng. [Đủ hàng có và không có thắng chắc](tables/tn02_strict_win_regions.csv).

{wins}

Ở TN03, n=2^26 minh họa p=16 có thể nằm sau vùng gần cực tiểu. Cột cuối lấy p nhỏ nhất có median trong 5% so với cực tiểu **riêng của mỗi block**, trên các p đã chạy. Bước lên p=16 báo `ΔT=T(p_mới)/T(p_trước)−1`. Giá trị dương là tăng thời gian. [Điểm gần cực tiểu](tables/scaling_plateau.csv) · [Mọi bước p](tables/tn03_thread_penalties.csv).

{macros}

{jumps}

Block 1 và 2 cùng ghi nhận Blocked-opt chậm thêm khi tăng 14→16 ở n=2^26 (+10,07%, +7,09%). Blocked và omp scan đổi hướng giữa hai block ở cùng bước. Điểm gần min và dấu của bước tăng p do đó trả lời hai câu hỏi khác nhau. [Đầy đủ bước p](tables/tn03_thread_penalties.csv).

{plot("TN03_efficiency","Efficiency TN03 theo n, p và baseline")}

Work/span giải thích vì sao thêm p chỉ giảm phần work chia được tới khi chiều sâu phụ thuộc và đồng bộ chi phối. Seq có work tuyến tính và tránh team startup. Hillis–Steele làm O(n log n) work. Blelloch có work O(n) với các mức lên/xuống cây có barrier. Blocked dùng phân đoạn liên tiếp và Blocked-opt gắn số lần đồng bộ, đọc partial sums với số tile. Trần Amdahl là mô hình của phần tuần tự cố định. Phần tuần tự suy ra từ tỷ lệ thực nghiệm trộn cả overhead, thời gian chờ và truy cập bộ nhớ. V3 thiếu số đo tách các chi phí này. [Nguồn scan]({SRC}/src/scan.c) · [Chẩn đoán Amdahl](tables/amdahl_and_saturation.csv).

TN04 giữ lượng việc mỗi thread L. Weak efficiency là `T(L,1)/T(pL,p)`, còn aggregate throughput so một thread là `(pL/T(pL,p))/(L/T(L,1))=p×weak efficiency`. Mốc lý tưởng là p× khi thời gian không đổi. Dưới đây là L=2^20, p=16. Hình bao quát cả hai L và mọi p đã định nghĩa. [Bảng weak scaling](tables/weak_scaling.csv) · [PDF weak scaling](figures/TN04_weak.pdf).

{totals}

Ở lát này, Copy qua mốc throughput 1× ở block 2 nhưng dưới mốc ở block 1. Omp scan vượt 1× trong cả hai block song còn xa đường lý tưởng 16×. Hai kết quả cần đọc với baseline một thread cùng kernel và lượng việc/thread. [Bảng weak scaling](tables/weak_scaling.csv).
""")


def block_size():
    sample={("67108864","16","512"),("67108864","16","32768"),("67108864","16","524288"),("1048576","16","524288")}
    example=table(["n","p","B","pB","K","Thread tile cuối","Tile I/O logic (byte)","Thời gian ms B1/B2","× vs B mặc định B1/B2"],
        [[n2(r["n"]),r["p"],r["B"],r["tile_elements"],r["K"],r["last_tile_active_threads"],r["nominal_tile_IO_B"],
          pair(r,"median_ms"),pair(r,"S")] for r in csv("tn07_tile_work") if (r["n"],r["p"],r["B"]) in sample])
    append("PER_EXPERIMENT_ANALYSIS",f"""
## TN07 · Tile, đồng bộ và số luồng có việc

B là tối đa số phần tử mỗi thread trong tile. Tile danh định có pB phần tử và K=ceil(n/(pB)). Tile cuối có `r=n−(K−1)pB` phần tử, tương ứng ceil(r/B) thread có input. Đủ p thread vẫn tham gia đồng bộ. `scan_blocked_opt` có một `omp barrier` trong thân tile (K lần explicit trên team) và một hội tụ ngầm khi kết thúc parallel region. Bảng tách hai loại. Input/output logic danh định là 8pB byte mỗi phía, tile cuối thực tế là 8r byte mỗi phía. Footprint này đếm một địa chỉ một lần dù source có thể đọc lại. [Worker]({SRC}/src/scan.c) · [180 cấu hình và baseline](tables/tn07_tile_work.csv).

{example}

{plot("TN07_tile_barriers","Thời gian kernel và K cho p=4/16 trên ba n")}

B nhỏ làm tăng số vòng đồng bộ và số lượt đọc bảng partial sums. B lớn đổi working set mỗi thread và mức đầy của tile cuối. Với n=2^20, p=16, B=524288 có K=1 nhưng chỉ hai thread có input. Cùng K vẫn có thể khác B, số luồng có việc hoặc locality. Thời gian theo K bao gồm toàn bộ thay đổi đó. Dữ liệu không tách riêng thời gian barrier hay xác nhận một B tối ưu chung. [Hiệu năng theo B và tập chưa bị trội](tables/block_choice.csv).

Baseline dùng cùng n, p, policy và B₀=32768. Có 165 đối chiếu B khác B₀ và 15 hàng tham chiếu đồng nhất. Lưới TN07 thiếu p=1 cùng B cho các B khác mặc định. 495 hàng self cũ (165 cấu hình × 3 cách tổng hợp) lệch B được đánh dấu `do_not_use` và không đi vào phân tích. [Tỷ lệ dùng chính thức](tables/tn07_tile_work.csv) · [Ngoại lệ legacy](tables/legacy_baseline_exceptions.csv).
""")


def uncertainty():
    cells=csv("gap_cv_classes")
    grid=table(["Gap >25%","Có block CV >20%","Số nguồn","Tỷ lệ / 1.071"],
        [[g,c,r["configurations"],p(r["fraction"])] for r,(g,c) in zip(cells,(("Không","Không"),("Không","Có"),
         ("Có","Không"),("Có","Có")))])
    append("STABILITY_ANALYSIS",f"""
## Phân loại kết hợp và kiểm toán quy tắc so sánh

{grid}

Gap đạt ở (772+99)/1.071 = **81,33%**. Đạt đồng thời Gap/CV ở 772/1.071 = **72,08%**. CV dùng SD mẫu chia mean theo block và nguồn đạt CV khi cả hai block đạt. Mẫu số là nguồn độc lập theo `measure_id`. Cả 200 nguồn vượt Gap vẫn tham gia các bảng pooled, block và so sánh chính. Mẫu số lát Gap/CV là **cặp** có cả baseline lẫn target đạt tiêu chí. [Tái phân loại](tables/gap_cv_classes.csv) · [Cột Gap/CV đầu vào](tables/source_pairs.csv).

Hướng là `S=T_baseline/T_target`, nên trên 1 có lợi cho target. Nhanh chắc yêu cầu hai nguồn đạt Gap/CV, median target lớn nhất nhỏ hơn median baseline nhỏ nhất giữa hai block, và `Q3_target < Q1_baseline` trong từng block. Chậm chắc đổi chỗ target và baseline. Dấu bằng không đạt tách. Vùng IQR là phân vị 25–75% của 10 rep trong process. Dải giữa hai tỷ lệ khớp lịch là `[min(S1,S2),max(S1,S2)]`. Sensitivity envelope trong CSV là `[min(T_baseline)/max(T_target),max(T_baseline)/min(T_target)]` khi cho phép ghép chéo median. Cả hai là phạm vi mô tả. [Kiểm tra bằng raw](scripts/review_metrics.py) · [Tỷ lệ và ratio_lo/ratio_hi](tables/matched_ratios.csv).

Fused/Par3 giữ cùng hướng ở 108/108 cặp. Lát Gap giữ 88/108, median pooled đổi từ 1,999× thành 1,984×. Lát Gap/CV giữ 77/108, median 1,989×. Cả ba giữ nguyên 76 thắng chắc. V5/Blocked-opt gốc có median 0,971× toàn lưới và 1,055× trên lát Gap/CV (6/9), cùng một thắng chắc. Các lát hậu kiểm mô tả độ nhạy và không thay kết quả chính. [Mẫu số và kết quả theo lát](tables/sensitivity.csv).
""")


def dossier():
    checks=json.loads((TABLES/"final_review_checks.json").read_text(encoding="utf-8"))
    counts=table(["Phạm vi","Số lượng đã kiểm tra"],
        [[label,f"{checks[k]:,}".replace(",",".")] for k,label in (
            ("independent_sources","Nguồn độc lập"),("blocks","Measurement block"),("reps","Repetition"),
            ("logical_configurations","Cấu hình logic"),("aliases","Alias"),("high_gap","Nguồn Gap >25%"),
            ("verified_baselines","Hàng tỷ lệ kiểm tra lại từ raw"),("missing_baselines","Baseline thiếu"))])
    append("DATA_INTEGRITY_AUDIT",f"""
## Kiểm toán độc lập khi review

Từ raw, script thứ hai tái tính median, CV và phân vị mỗi block, cùng median trực tiếp của 20 rep. Sau đó nối ma trận niêm phong theo cả ID logic và ID nguồn của target và baseline. Kiểm tra khớp các chiều theo từng phép so sánh, cả hai hướng nhanh/chậm chắc, ratio envelope, efficiency và tổng throughput weak scaling. Ngoại lệ scope omp scan so Seq được ghi rõ. [Kiểm tra thực thi](scripts/review_metrics.py) · [Số hàng theo TN và phép so sánh](tables/final_baseline_audit.csv).

{counts}
""")
    append("FULL_ANALYSIS_REPORT","""
## Kết quả sau review

TN10 tách cải thiện so Par3 khỏi khả năng vượt Seq và cung cấp timing tuyệt đối theo retention. TN05 tách chuỗi từng bước khỏi đối chứng bỏ một kỹ thuật và so hai implementation gốc. TN02–04 tách efficiency theo baseline và tính throughput weak scaling. TN07 nối mỗi tỷ lệ với K, số thread có input ở tile cuối và footprint logic. [Kết quả cuối](FINAL_RESULTS_SUMMARY.md) · [Biên bản review](FINAL_REVIEW_REPORT.md).
""")
    append("EXECUTIVE_SUMMARY","""
Tỷ lệ pooled Fused/Par3 trải từ 1,198× đến 3,321× (median 1,999×). Khi đổi sang Seq, Fused thắng chắc 30/108 và Par3 thắng chắc 8/108. Có 871/1.071 nguồn đạt Gap và 772/1.071 đạt cả Gap/CV. [Heatmap](figures/TN10_fused_par3_heatmap.pdf) · [Kết quả cuối và mẫu số](FINAL_RESULTS_SUMMARY.md).
""")
    append("RESEARCH_FINDINGS","""
## Bằng chứng bổ sung

- Hiệu ứng V5 so Blocked-opt gốc đổi phía 1× khi chuyển từ toàn lưới sang lát Gap/CV. Một lợi thế bảo thủ giữ nguyên. [Phân tích TN05](OPTIMIZATION_ANALYSIS.md) · [Độ nhạy](tables/sensitivity.csv).
- Ở TN07, cùng K có thể ứng với B khác và số luồng có input khác. K giúp giải thích cơ hội đồng bộ nhưng không định lượng chi phí của barrier. [Lưới tile](tables/tn07_tile_work.csv).
- Vùng thắng chắc Seq của Blocked và Blocked-opt phụ thuộc cả n và p. Hai hàng efficiency theo hai baseline cần đưa vào cùng hình khi thảo luận scalability. [Điểm thắng theo n](tables/tn02_strict_win_regions.csv) · [Efficiency](figures/TN03_efficiency.pdf).
""")
    append("THREATS_TO_VALIDITY","""
Đối với TN10, retention đồng thời thay đổi số lần ghi và mẫu dữ liệu của điều kiện lọc. Vì thiếu bộ đếm nhánh và cache, dữ liệu không nhận diện riêng chi phí branch prediction hay lượng DRAM. Đối với TN07, B thay đổi cả số tile, vùng dữ liệu đọc lại và occupancy. Số lần đồng bộ theo source không định danh chi phí mỗi lần. [Mô hình truy cập và giới hạn](ALGORITHM_COMPARISON.md) · [Kết quả TN07/TN10](PER_EXPERIMENT_ANALYSIS.md).
""")
    append("REPORT_UPDATE_PLAN","""
## Hình và phạm vi đưa vào LaTeX

Ưu tiên [heatmap TN10](figures/TN10_fused_par3_heatmap.pdf) cùng [thời gian tuyệt đối và speedup](figures/TN10_compaction.pdf), [quá trình V0–V5](figures/TN05_evolution.pdf) cùng [ablation](figures/TN05_ablation.pdf), [efficiency hai baseline](figures/TN03_efficiency.pdf), [weak scaling](figures/TN04_weak.pdf) và [tile/barrier TN07](figures/TN07_tile_barriers.pdf). Dùng PDF vector và chú thích n, p, B, baseline, đơn vị. Ghi rõ B1/B2 là measurement block. IQR và vùng giữa hai tỷ lệ block đều là vùng mô tả.

Trong báo cáo chính, chỉ ghi TN06 chưa nghiệm thu ở phạm vi và hạn chế. Giữ các lần thử, chẩn đoán, biểu đồ A/A và quyết định trong [hồ sơ nghiên cứu riêng](TN06_FINAL_STUDY.md). Không đưa tỷ trọng pha chưa kiểm chứng vào báo cáo.
""")
    append("README","""
## Bộ hồ sơ sau review

- [Biên bản review](FINAL_REVIEW_REPORT.md) · [Checklist](FINAL_ACCEPTANCE_CHECKLIST.md) · [Kết quả cuối](FINAL_RESULTS_SUMMARY.md) · [Thay đổi](ANALYSIS_CHANGELOG.md).
- [Hình heatmap TN10](figures/TN10_fused_par3_heatmap.pdf) · [Từng tọa độ retention và timing](tables/tn10_absolute_vs_seq.csv) · [Số tile/barrier theo B](tables/tn07_tile_work.csv).
- Hình đường dùng màu cố định theo thuật toán, B1 nét liền và B2 nét đứt. Nét chấm dành cho mốc lý tưởng hoặc B mặc định. B là block size thuật toán, B1/B2 là hai measurement block. Với timing, dải tô là IQR từng block. Với tỷ lệ, dải tô nối hai tỷ lệ cùng lịch. Các dải mô tả độ phân tán hay độ nhạy. Heatmap gắn dấu sao tại tọa độ đạt quy tắc bảo thủ được ghi trong chú thích.
- Kiểm tra tái lập byte-for-byte của script tạo bảng, báo cáo và hình bằng `python3 -B scripts/build.py --check-rebuild`. Thời điểm ghi vào biên nhận kiểm toán cuối thay đổi theo lần chạy. Manifest ghi hash, số dòng, nguồn và script tạo của từng artifact. Hình đủ điều kiện trích vào LaTeX có PDF vector. Hình TN06 chỉ thuộc hồ sơ riêng.
""")
    out("FINAL_REVIEW_REPORT",f"""
# Biên bản review phân tích Combined V3

Run `{RID}`. Đủ dữ liệu cho toàn bộ phép so sánh đã định nghĩa trong phạm vi Combined. [Kiểm toán độc lập](tables/final_review_checks.json) · [Biên nhận bảo toàn](tables/preservation.json).

{counts}

## Đối chiếu các kết luận

| Hạng mục | Kết quả và cách kiểm tra |
| --- | --- |
| TN01 | Correctness không ghép vào bảng timing. Kết quả hai suite và commit snapshot lưu trong [audit](tables/audit.json). |
| TN02–TN04 | Khớp self p=1, Seq p=1 hoặc weak cùng lượng việc/thread. Công bố miền thắng tại điểm đã đo, chỉ ra suy giảm và plateau theo hai block. [Scalability](ALGORITHM_COMPARISON.md) |
| TN05 | Tách bước liền kề, leave-one-out và kernel gốc. V4 và ablation đệm kép dùng chung nguồn. Assembly xác nhận bỏ pragma vẫn có vector code. [Phân tích tối ưu](OPTIMIZATION_ANALYSIS.md) |
| TN06 | Chưa nghiệm thu. Chi tiết và giới hạn của kiểm chứng nằm trong [hồ sơ riêng](TN06_FINAL_STUDY.md). |
| TN07 | Các tỷ lệ dùng cùng n,p với B mặc định. 495 hàng self legacy lệch B đã được gắn cờ và loại khỏi tập phân tích. [Tile và timing](tables/tn07_tile_work.csv) |
| TN08–TN09 | Copy dùng cùng n,p; binding giữ các chiều khác cố định. Effective GB/s và mask guest mô tả đúng phạm vi đo. [Bảng băng thông](tables/bandwidth.csv) · [Baseline theo TN](tables/final_baseline_audit.csv) |
| TN10 | Fused/Par3 giữ hướng ở 108/108, 76 thắng chắc. Fused và Par3 có đối chiếu Seq riêng; lưới lưu cả thời gian tuyệt đối. [Heatmap](figures/TN10_fused_par3_heatmap.pdf) · [Giá trị và attempt](tables/tn10_fused_par3_grid.csv) |

## Kết luận review

Kết quả chính giữ toàn bộ nguồn hợp lệ. IQR, đối chiếu hai block và lát Gap/CV bổ sung góc nhìn về độ nhạy. Mỗi tỷ lệ khớp Run ID và baseline. Các nhận định về cơ chế cache, branch prediction, chi phí đồng bộ và DRAM giới hạn theo loại bằng chứng đã thu. [Hạn chế](THREATS_TO_VALIDITY.md) · [Checklist](FINAL_ACCEPTANCE_CHECKLIST.md).
""")
    out("FINAL_ACCEPTANCE_CHECKLIST",f"""
# Checklist nghiệm thu phân tích V3

- [x] Đối chiếu số nguồn, block, rep, alias và cấu hình logic với raw và ma trận. [Số đếm](tables/final_review_checks.json)
- [x] Tái tính median 20 rep, tỷ lệ hai block, hướng, IQR, sensitivity envelope và cờ so sánh bảo thủ. [Kiểm tra độc lập](scripts/review_metrics.py)
- [x] Kiểm toán {checks['verified_baselines']:,} hàng baseline theo phạm vi, không thiếu baseline. TN07 dùng so B mặc định, loại các self legacy lệch B. [Theo TN](tables/final_baseline_audit.csv) · [Ngoại lệ](tables/legacy_baseline_exceptions.csv)
- [x] Đủ 108 tọa độ TN10, 216 đối chiếu Seq tách theo kernel và heatmap dấu sao đúng lưới. [Lưới](tables/tn10_fused_par3_grid.csv) · [Thời gian tuyệt đối](tables/tn10_absolute_vs_seq.csv)
- [x] TN05 có chuỗi V0–V5, ablation và so hai kernel gốc với provenance. [Phân tích](OPTIMIZATION_ANALYSIS.md)
- [x] Bổ sung efficiency, vùng thắng chắc, plateau, bước tăng p và aggregate throughput TN02–TN04. [Scalability](ALGORITHM_COMPARISON.md)
- [x] TN07 đủ 180 cấu hình với pB, K, barrier, tile cuối, I/O và timing. [Bảng TN07](tables/tn07_tile_work.csv)
- [x] Tái phân loại Gap/CV, giữ 200 high-Gap sources trong kết quả chính. [Bốn nhóm](tables/gap_cv_classes.csv)
- [x] Xuất hình thống nhất màu, nét và đơn vị. Kiểm tra PDF vector trong pipeline. [Quy ước](README.md) · [Manifest](ARTIFACT_MANIFEST.csv)
- [x] Verify SHA-256 Combined và báo cáo hiện tại sau phân tích. [Receipt](tables/preservation.json)
- [x] TN06 giữ hồ sơ riêng và xuất hiện ở phạm vi/hạn chế trong kế hoạch cập nhật. [Kế hoạch](REPORT_UPDATE_PLAN.md)
""")
    out("FINAL_RESULTS_SUMMARY","""
# Kết quả cuối của Combined V3

| Câu hỏi | Kết quả trong phạm vi đo |
| --- | --- |
| Fusion cải thiện compaction bao nhiêu? | Fused nhanh hơn Par3 trong cả hai block tại 108/108. Có 76/108 thắng chắc. Pooled median theo tọa độ 1,999×, min–max 1,198–3,321×, IQR 0,922×. [Lưới và thống kê nhóm](tables/tn10_fused_par3_groups.csv) |
| Có vượt Seq không? | Fused 30/108 thắng chắc và Par3 8/108. Cần đọc tốc độ tương đối cùng thời gian tuyệt đối theo retention. [So Seq](tables/tn10_absolute_vs_seq.csv) |
| Tối ưu nào có bằng chứng rõ? | Ablation private offsets 1,436× và 6/9 thắng chắc; double buffer 1,490× và 3/9 thắng chắc. V5 so Blocked-opt gốc có median 0,971× và một lợi thế chắc. [Các đối chứng](OPTIMIZATION_ANALYSIS.md) |
| Tăng p tới đâu? | Điểm gần min cả hai block thay đổi theo thuật toán. Tại n=2^26, p nhỏ nhất trong 5% cực tiểu từ 4 đến 12. Weak throughput scaling dùng p×weak efficiency. [Scalability](ALGORITHM_COMPARISON.md) |
| B có giá trị tối ưu chung? | 17/165 lợi thế chắc và 40/165 chậm chắc so B mặc định. K phản ánh số lần barrier explicit theo source. Việc đổi B cũng đổi locality và số thread có input. [TN07](PER_EXPERIMENT_ANALYSIS.md) |
| Độ ổn định có đổi thông điệp chính? | 81,33% nguồn đạt Gap, 72,08% đạt cả Gap/CV. Giữ dữ liệu đầy đủ, và dùng lát độ nhạy để xác nhận Fused/Par3 giữ hướng nhưng kết luận phổ quát về V5 chưa được hỗ trợ. [Giải thích và mẫu số](STABILITY_ANALYSIS.md) |
| TN06 thuộc phạm vi nào? | Chưa nghiệm thu và chỉ ghi nhận trong phạm vi/hạn chế của báo cáo chính. [Hồ sơ riêng](TN06_FINAL_STUDY.md) |
""")
    out("ANALYSIS_CHANGELOG","""
# Thay đổi trong lần review cuối

- Thêm phép tái tính và kiểm tra độc lập từ raw và ma trận. Công bố bảng baseline theo phép so sánh, bốn nhóm Gap/CV và các bất biến.
- TN10 thêm heatmap 108 tọa độ và dấu sao, thống kê theo n/p/retention, thời gian tuyệt đối và speedup Fused, Par3 so Seq.
- TN05 thêm hình V0→V5 và mô tả tương tác offset, double buffer, vectorizer. Giữ phép so với kernel gốc riêng.
- TN02–TN04 thêm efficiency, điểm thắng Seq, suy giảm, plateau và aggregate throughput scaling. TN07 thêm cấu trúc tile/barrier, baseline và hình K so thời gian.
- Chuẩn hóa palette, measurement block, vùng IQR và vùng tỷ lệ. Thêm PDF vector và kiểm tra định dạng trong build.
- Cập nhật kế hoạch LaTeX với phạm vi TN06. Thay đổi nằm trong bộ phân tích. [Receipt SHA-256 của Combined và báo cáo hiện tại](tables/preservation.json).
""")


if __name__=="__main__":
    compaction()
    optimization()
    scalability()
    block_size()
    uncertainty()
    dossier()
