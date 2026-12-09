"""Generate the analysis narrative and every embedded quantitative table."""
import json
import math
import statistics as st
from collections import Counter

from derive import BASE, OUT, TABLES, RID, read, group_rows


def csv(name):
    return read(TABLES/f"{name}.csv")


def out(name,text):
    (OUT/f"{name}.md").write_text(text.strip()+"\n",encoding="utf-8")


def table(headers, rows):
    escape=lambda x:str(x).replace("|",r"\|")
    return "\n".join(["| "+" | ".join(headers)+" |","| "+" | ".join(["---"]*len(headers))+" |"]+
                     ["| "+" | ".join(map(escape,r))+" |" for r in rows])


def p(x):
    return f"{float(x):.2%}"


def f(x):
    return f"{float(x):.3f}"


def n2(x):
    return f"2^{int(x).bit_length()-1}" if int(x)&(int(x)-1)==0 else f"{int(x):,}"


def nfmt(x):
    return f"{int(x):,}"


def flag(r,k):
    return r[k]=="True"


def plot(name,alt):
    return f"![{alt}](figures/{name}.png)"


DATA=csv("matched_ratios")
PAIRS=csv("source_pairs")
COVER=csv("coverage_by_TN")
SENS=csv("sensitivity")
AUDIT=json.loads((TABLES/"audit.json").read_text())
SRC=f"../runs/{RID}/source"
R=f"../runs/{RID}"


def comparisons(tn,metric,above_p1=False):
    return [r for r in DATA if r["tn"]==tn and r["metric"]==metric and not flag(r,"same_source")
            and (not above_p1 or int(r["p"])>1)]


def count(rs,key):
    return sum(flag(r,key) for r in rs)


def comparison_row(tn,metric,name,above_p1=False):
    rs=comparisons(tn,metric,above_p1)
    return [name,len(rs),f(st.median(float(r["Sp"]) for r in rs)),count(rs,"faster_both"),count(rs,"slower_both"),
            count(rs,"robust_faster"),count(rs,"robust_slower"),count(rs,"sign_flip")]


def comparison_table(rows):
    return table(["So sánh","Cặp","Median S pooled","S>1 hai block","S<1 hai block","Nhanh chắc","Chậm chắc","Đổi dấu"],rows)


def sample(r):
    return (f"{r['algo']}, n={n2(r['n'])}, p={r['p']}, "
            f"S1={f(r['S1'])}× và S2={f(r['S2'])}× (pooled {f(r['Sp'])}×), `{r['measure_id']}`")


def per_experiment():
    seq2=comparisons("TN02","seq",True)
    best2=max((r for r in seq2 if flag(r,"robust_faster")),key=lambda r:float(r["Sp"]))
    seq3=comparisons("TN03","seq",True)
    self3=comparisons("TN03","self",True)
    best3=max(self3,key=lambda r:float(r["Sp"]))
    weak=comparisons("TN04","weak",True)
    bw=[r for r in csv("bandwidth") if r["n"]=="67108864" and r["block_id"]=="pooled"]
    bwrows=[]
    for algo in ("seq","copy","blocked","blocked_opt"):
        a=max([r for r in bw if r["algo"]==algo],key=lambda r:float(r["effective_GB_s"]))
        bwrows.append([algo,a["threads"],f(a["effective_GB_s"]),f(a["copy_fraction"]),a["measure_id"]])
    compact=comparisons("TN10","compact_seq",True)
    best10=max(compact,key=lambda r:float(r["Sp"]))
    bind=comparisons("TN09","bind_false")
    out("PER_EXPERIMENT_ANALYSIS",f"""
# Phân tích TN01–TN10 theo giao thức V3

Các giả thuyết dưới đây là kỳ vọng cơ chế dùng để diễn giải dữ liệu đã thu. Cùng điều kiện nền cho các TN timing là int64, seed 2026, cùng binary GCC 15.2, PASSIVE/spread/threads, 2 block xáo trộn, mỗi block 10 rep và hai warm-up. TN09 chủ động đổi bind và TN06 dùng Run ID chẩn đoán riêng. Thời gian kernel là biến đáp ứng cơ sở. Các thống kê, cỡ mẫu và đường dẫn về attempt nằm trong [bảng timing theo yêu cầu logic](tables/logical_timings.csv), [bảng ghép baseline](tables/matched_ratios.csv) và [coverage](tables/coverage_by_TN.csv). Các từ “nhanh chắc” và “chậm chắc” dùng quy tắc bảo thủ hai block mô tả trong [báo cáo phương pháp](FULL_ANALYSIS_REPORT.md).

## TN01 · Correctness

**Câu hỏi.** Các hiện thực có cho đúng tổng tiền tố bao hàm và compaction ổn định thứ tự trong miền benchmark không? Kỳ vọng là đầu ra từng phần tử trùng tích lũy tuần tự, kể cả biên n, đội luồng, input và tỷ lệ giữ. Biến độc lập là thuật toán, n, p, B, seed/retention theo suite. Biến phụ thuộc là kết quả chính xác, count, canary và team, không dùng thời lượng suite để xếp hạng.

**Kết quả.** Gốc 945/945 ca, mở rộng 51.940/51.940 ca. Mọi process timing có kết quả team/check qua guard. Driver xác thực toàn bộ đầu ra ở warm-up đầu và rep cuối, count compaction mỗi rep. Prefix có cộng số nguyên nên so giá trị trực tiếp. Các chiều nguồn hỗ trợ trường hợp cận biên trong suite, không chứng minh đúng với tràn int64, truyền mảng chồng nhau, gọi đồng thời các kernel có scratch tĩnh hoặc p ngoài giới hạn. [Bằng chứng TN01](tables/audit.json) · [Source driver]({SRC}/experiments_v2/src/bench.c) · [Suite mở rộng]({SRC}/experiments_v2/tests/correctness.c).

## TN02 · Size scaling

**Câu hỏi.** Khi tăng n, chi phí cố định được khấu hao đến đâu và khi nào kernel song song vượt Seq? Kỳ vọng ở n nhỏ là team/barrier chiếm phần lớn thời gian, ở n lớn chi phí truy cập và phụ thuộc scan tăng vai trò. Biến độc lập là n từ 2¹⁶ đến 2²⁷, thuật toán và p=1,2,4,8,12,16 cho các kernel song song. B mặc định. So thời gian với Seq cùng n và với phiên bản p=1 của cùng kernel. Copy là tham chiếu truy cập, không dùng như thuật toán prefix.

**Kết quả.** {sum(float(r['Sp'])<1 for r in seq2)}/{len(seq2)} cặp p>1 có pooled speedup dưới 1 so Seq và {count(seq2,'robust_faster')} cặp vượt Seq theo quy tắc hai block. Ví dụ mạnh nhất trong tập đạt quy tắc là {sample(best2)}. Đây là một tọa độ, không là mốc hòa vốn cố định. Dãy `confirmed_n` ghi các n thắng chắc, có thể gián đoạn. Hệ số chi phí O(n log n) của Hillis–Steele vẫn xuất hiện trên các n lớn. Với Blelloch, work tuyến tính không loại được nhiều mức đồng bộ. [Điểm thắng theo n](tables/size_crossover.csv) · [Speedup đầy đủ](tables/matched_ratios.csv).

{plot("TN02_size","Median hai block và IQR theo kích thước")}

## TN03 · Strong scaling

**Câu hỏi.** Ở n cố định, p tăng có rút latency, giúp vượt Seq hay chỉ rút thời gian so p=1 cùng thuật toán? Kỳ vọng lợi ích bão hòa khi đồng bộ, giới hạn băng thông và đường phụ thuộc phối hợp. Lưới n là 2¹⁶, 2¹⁸, 2²⁰, 2²³, 2²⁶ và p=1,2,4,6,8,10,12,14,16. Biến phụ thuộc là wall-time, S, E, throughput và chi phí phân bổ theo team. Giữ hai baseline riêng.

**Kết quả.** So Seq ở p>1 có {sum(float(r['Sp'])<1 for r in seq3)}/{len(seq3)} pooled dưới 1. So self p=1 ở p>1 có {sum(float(r['Sp'])<1 for r in self3)}/{len(self3)} pooled dưới 1. Điểm self cao nhất là {sample(best3)}. Với omp scan, so Seq bao gồm chi phí buffer mà compiler để trong timer của omp scan. Hệ số Amdahl từ wall-time là chẩn đoán của toàn cơ chế, chưa phải đo tỷ lệ code tuần tự. Kiểm tra các bước p, kể cả 12→14 và 14→16, trong [tỷ lệ p liên tiếp](tables/scaling_increments.csv). [Mô hình và bão hòa](tables/amdahl_and_saturation.csv).

{plot("TN03_strong","Hai loại speedup theo p và n")}

## TN04 · Weak scaling

**Câu hỏi.** Giữ lượng việc mỗi luồng w=n/p cố định có giữ wall-time gần T(w,1) không? Tăng p đi cùng n tăng, nên dung lượng tổng, cache dùng chung và số người tham gia barrier cũng đổi. So w=2¹⁶, 2²⁰, p=1,2,4,8,16 trên 5 scan song song và Copy. Mốc là cùng thuật toán ở n=w, p=1. Throughput lý tưởng tăng p lần, hiệu suất weak là T(w,1)/T(pw,p).

**Kết quả.** Cả {len(weak)} điểm p>1 có tỷ lệ pooled dưới 1. Median qua lưới hiện tại là {f(st.median(float(r['Sp']) for r in weak))}×. Điểm cao nhất vẫn chỉ {sample(max(weak,key=lambda r:float(r['Sp'])))}. Điều này mô tả weak scaling theo latency. Throughput tổng có thể vẫn tăng vì mức việc lớn hơn, đọc cột `aggregate_scaling`. Toàn bộ TN04 dùng lại nguồn TN02, không tạo process độc lập mới. Hillis–Steele/Blelloch còn đổi số mức theo n, trong khi Copy phản ánh tài nguyên bộ nhớ chia sẻ. [Thống kê yếu và nguồn](tables/weak_scaling.csv).

{plot("TN04_weak","Hai mức workload trên mỗi luồng")}

## TN05 · Ablation và phiên bản

**Câu hỏi.** Tiling, padding, pragma SIMD, offset riêng và double buffer có thay đổi latency trong cùng nhóm tọa độ không? Kỳ vọng giảm đồng bộ hoặc tăng locality cho trường hợp phù hợp. So chuỗi V0→V5, năm biến thể bỏ tối ưu với V5, và V5 với Blocked-opt gốc. n∈{{2²⁰,2²³,2²⁶}}, p∈{{4,8,16}}. Biến phụ thuộc là tỷ lệ median theo block và khả năng giữ hướng hiệu ứng. V0 thực thi Blocked và no_double_buffer dùng V4.

**Kết quả.** V5 nhanh chắc hơn no_private_offsets tại {count(comparisons('TN05','drop_private_offsets'),'robust_faster')}/9 và no_double_buffer tại {count(comparisons('TN05','drop_double_buffer'),'robust_faster')}/9. V3/V2 có {count(comparisons('TN05','step_v3_pragma'),'sign_flip')}/9 đổi hướng. Assembly có `vpaddq` YMM ở cả V5 và no_simd_pragma, nên hiệu ứng so sánh là thay đổi pragma trong build này. Cơ chế offset riêng/double buffer còn đổi đường đồng bộ. Tiling có thể tăng số barrier và chi phí carry nếu tile nhỏ. [Phân tích tối ưu](OPTIMIZATION_ANALYSIS.md) · [Assembly](tables/assembly_checks.csv).

{plot("TN05_ablation","Tỷ lệ V5 với đối chứng theo tọa độ")}

## TN06 · Thời gian pha

**Câu hỏi.** Có thể đo thời gian theo pha V5 mà vẫn giới hạn được can thiệp ở mức đã duyệt không? Biến độc lập theo từng giai đoạn là instrumentation, thứ tự, phiên, timer, cách ghép cặp và số lần gọi trong batch. Đáp ứng là wall-time, H, CV, Gap, độ phân giải các khoảng theo thread và P90 A/A. Hồ sơ gốc kiểm tra n=2²⁰, p=4/16 theo A–B/B–A. Redesign thêm p, n, chế độ đo và đối chứng sham trong phạm vi của pilot. Noise Study giữ V5 ở cả hai nhãn.

**Kết quả.** Original/calibration và confirmation chưa đủ điều kiện, review01 NO-GO 4/4 tọa độ, noise01 dừng sớm 1/6 phiên. Thiết kế batch không đưa P90 dưới 5% trong phiên A/A quan sát được. 15 cấu hình timing TN06 chính thức chưa thu. Các khoảng đo chỉ là chẩn đoán, không thể suy ra tỷ trọng pha của V5. [Báo cáo riêng TN06](TN06_FINAL_STUDY.md).

## TN07 · Block size

**Câu hỏi.** B nào giảm thời gian do locality và đồng bộ cùng lúc? So Blocked-opt tại n=2²⁰,2²³,2²⁶, p=2,4,8,12,16, B=2⁹…2²⁰. Mốc là B=2¹⁵ cùng tọa độ và block. Giá trị tối ưu mô tả là argmin theo block. Tập ứng viên hữu ích loại chỉ B bị một B khác thắng chắc.

**Kết quả.** Ở lưới ngoài B mặc định, {count(comparisons("TN07","default_B"),"robust_faster")}/165 nhanh chắc hơn mặc định, {count(comparisons("TN07","default_B"),"robust_slower")}/165 chậm chắc. B nhỏ tăng số tile ceil(n/(Bp)) và số lần barrier, B lớn có thể giảm locality hoặc làm nhiều thread trống ở tile cuối. Hai block cho vài mức B tốt nhất khác nhau, nên kết luận dùng tập không bị trội theo quy tắc thay cho một B duy nhất. [Tập B và điểm tốt nhất](tables/block_choice.csv).

{plot("TN07_block_size","Medians/IQR của Blocked-opt theo B")}

## TN08 · Băng thông hiệu dụng

**Câu hỏi.** Scan tiến gần Copy đến mức nào trong cùng n, p, bind và block? Biến độc lập là n=2¹⁶,2²⁰,2²³,2²⁶,2²⁷, p trong lưới nền, Copy, Blocked, Blocked-opt và Seq. Seq chỉ p=1. Báo 16n/T theo GB/s thập phân và Tcopy/Tkernel. Mô hình Blocked và Blocked-opt dùng tối thiểu 24n byte truy cập logic bậc chính từ hai lượt đọc và một lượt ghi. Cache có thể phục vụ lượt đọc lại.

Các cực đại pooled riêng ở n=2²⁶ trong lưới đã đo có thể ở p khác nhau. Cột Copy fraction dùng đúng cùng p.

{table(["Kernel","p tại max","16n/T (GB/s)","Tcopy/Tkernel","Nguồn"],bwrows)}

Copy dùng vòng truy cập liên tiếp có SIMD và không tính tổng tiền tố. Vì vậy throughput hiệu dụng của Copy là mốc đo của kernel này. Thiếu bộ đếm DRAM nên không xác nhận băng thông vật lý hoặc số byte đọc từ RAM. TN08 tái sử dụng toàn bộ nguồn từ TN02. [Bảng băng thông hai block và mô hình byte](tables/bandwidth.csv).

{plot("TN08_copy","Băng thông hiệu dụng của Copy, Blocked và Blocked-opt")}

## TN09 · Binding và affinity guest

**Câu hỏi.** Đổi false/close/spread dưới wait PASSIVE có giảm thời gian một cách nhất quán không? Hai kernel Blocked/Blocked-opt, n=2²⁰ và 2²⁶, sáu mức p. So chính với false và so phụ spread/close cùng block. Mỗi policy đo độc lập và driver lưu TEAM/affinity guest ở warm-up đầu. Kỳ vọng balance hoặc locality thay đổi tùy cách hệ thống ảo ánh xạ CPU.

**Kết quả.** {count(bind,"robust_faster")}/48 so sánh close/spread với false nhanh chắc, {count(bind,"sign_flip")}/48 đổi hướng qua block. Ngay cả cùng bind spread, nguồn TN09 được đo riêng vì có probe. Dữ liệu ghi mask vCPU nhưng không cho phép tách P/E core hay gán khác biệt cho migration host. [Tỷ lệ theo policy](tables/matched_ratios.csv) · [Audit attempts và stdout affinity]({R}/attempts).

{plot("TN09_affinity","Bind ở workload lớn so với false")}

## TN10 · Stream compaction

**Câu hỏi.** Fused giảm chi phí tạo mảng cờ/vị trí của Par3, và khi nào cả hai vượt Seq? n=2²⁰,2²³,2²⁶, p=1,2,4,8,12,16 cho Par3/Fused, retention 0/10/25/50/75/100%. Dùng input/predicate xác định target count, Seq cùng n và retention, Par3 cùng p, cùng block. Đo thời gian, throughput đầu vào và count đầu ra. Seq quét có nhánh predicate, Par3 tạo flags và positions rồi scatter, Fused đếm và phân phối offset theo tile, giảm hai mảng phụ lớn. Retention thay đổi số ghi và hành vi nhánh, nên không giả định tỷ lệ tốc độ đơn điệu.

**Kết quả.** Fused nhanh hơn Par3 ở cả hai block tại 108/108 tọa độ, 76/108 đạt quy tắc chắc. So Seq ở p>1 vẫn có {sum(float(r['Sp'])<1 for r in compact)}/{len(compact)} pooled dưới 1 khi gộp hai thuật toán song song. Điểm vượt Seq lớn nhất ở tập này là {sample(best10)}, retention {best10['retention']}%. Mức tăng tốc phụ thuộc n, p và tỷ lệ giữ. Count ở biên 0 và 100% nằm trong guard, nên không xem các điểm biên là lỗi dữ liệu chỉ vì tốc độ khác xu hướng. [Tỷ lệ theo retention](tables/compaction_retention.csv) · [Timing và count](tables/logical_timings.csv).

{plot("TN10_compaction","Compaction so với Seq qua 6 tỷ lệ giữ")}
""")


def algorithm():
    self3=comparisons("TN03","self",True)
    seq3=comparisons("TN03","seq",True)
    self10=comparisons("TN10","compact_self",True)
    supercell=next((r,b) for r in self10 for b in ("S1","S2") if float(r[b])>int(r["p"]))
    r,b=supercell
    fits=[r for r in csv("amdahl_and_saturation") if r["n"]=="67108864"]
    plateau={r["algo"]:r for r in csv("scaling_plateau") if r["n"]=="67108864"}
    rows=[]
    for (algo,),a in sorted(group_rows(fits,"algo").items()):
        rows.append([algo,a[0]["best_p"],a[1]["best_p"],plateau[algo]["first_p_near_best_both"],
                     f(a[0]["fitted_serial"]),f(a[1]["fitted_serial"]),f(a[0]["rmse_Tp_over_T1"]),f(a[1]["rmse_Tp_over_T1"])])
    out("ALGORITHM_COMPARISON",f"""
# So sánh thuật toán và khả năng scale

## Mô hình từ triển khai

| Kernel | Work và cấu trúc | Kỳ vọng và cơ chế hạn chế |
|---|---|---|
| Seq | O(n), một chuỗi cộng tích lũy | Đường phụ thuộc dài nhưng không có team, barrier hoặc scratch n phần tử |
| Hillis–Steele | O(n log n), hai buffer luân phiên qua các offset | Nhiều lượt đi qua mảng và đồng bộ mỗi mức. Có thể scale theo p so chính nó mà vẫn thua Seq |
| Blelloch | O(n) với m=next_pow2(n), upsweep/downsweep và đổi sang inclusive | Work tốt hơn Hillis–Steele, nhiều mức đồng bộ, stride và số nút hữu ích giảm gần gốc |
| Blocked | O(n+p), reduce đoạn → offset → scan đoạn | Ít barrier, offset theo team và đọc input hai lượt. Tổng đoạn liền nhau có khả năng chia sẻ dòng cache |
| Blocked-opt gốc | O(n+Kp²) với K=ceil(n/(pB)); span phần phụ thuộc offset O(Kp) ngoài scan cục bộ | Một barrier/tile, padding, offset riêng, đệm kép. Tăng B giảm K, thay locality và độ cân bằng tile |
| omp scan | GCC/libgomp triển khai inscan trong phạm vi timing có scratch | Dễ biểu đạt thuật toán. Quản lý scratch và runtime có ảnh hưởng ở n/p và build đã đo |
| Copy | O(n), vòng đọc/ghi streaming không mang phụ thuộc prefix | Mốc hiệu dụng cho bộ nhớ ở cùng điều kiện, có vectorization |
| Par3/Fused | Compaction ổn định. Par3 tạo flag và vị trí rồi scatter. Fused giữ count/offset từng tile | Fused giảm mảng phụ và lượt truy cập logic, còn nhánh predicate và chi phí ghi theo retention |

Work O(Kp²) của Blocked-opt là công việc tổng trong vòng offset riêng. Mỗi trong p worker đọc p tổng mỗi tile. K còn điều khiển số lần barrier. Hai tile liên tiếp dùng hai buffer để worker nhanh có thể tiến trước trong khi worker khác còn đọc tile hiện tại. Barrier của tile kế tiếp tạo điều kiện an toàn khi dùng lại buffer cũ. Lợi ích cache và false sharing là suy luận từ đường truy cập và bố trí scratch. [Source scan]({SRC}/src/scan.c) · [Source compaction]({SRC}/src/compact.c) · [Blelloch](https://www.cs.cmu.edu/~scandal/papers/CMU-CS-90-190.html).

## Speedup, efficiency và chi phí phân bổ

{comparison_table([comparison_row("TN03","seq","TN03 vs Seq, p>1",True),
                    comparison_row("TN03","self","TN03 self, p>1",True),
                    comparison_row("TN10","compact_seq","TN10 vs Seq, p>1",True),
                    comparison_row("TN10","compact_self","TN10 self, p>1",True)])}

Speedup S là tỷ lệ dương giữa hai thời gian. S<1 biểu thị chạy chậm hơn baseline. TN03 có {sum(float(x["Sp"])<1 for x in self3)}/{len(self3)} self pooled dưới 1 và {sum(float(x["Sp"])<1 for x in seq3)}/{len(seq3)} pooled dưới 1 so Seq. E=S/p. Với self, chi phí phân bổ (pT_p-T_self,1) có đơn vị team-giây. Nó tính cả thời gian chờ theo sức chứa của team và không đo tổng CPU time. Phạm vi pooled của (pT_p-T_self,1) ở TN03 là {min(float(x["overheadp_allocated_s"]) for x in self3):.6f}–{max(float(x["overheadp_allocated_s"]) for x in self3):.3f} team-giây. Chênh chi phí còn gồm công việc khác đi, wait, xung, cache và layout.

Không thấy self TN03 vượt p trong các block p>1. TN10 có một hiện tượng cục bộ: {sample(r)}, retention {r['retention']}%, block {b[-1]} vượt p còn pooled dưới p. Có thể liên quan cache, nhiễu hoặc hiệu ứng vị trí, chưa đủ lặp lại để khẳng định superlinear. So Fused/Par3 là tỷ lệ giữa hai thuật toán cùng p và không dùng để gọi superlinear. [Tỷ lệ và chi phí từng block](tables/matched_ratios.csv).

## Điểm gần bão hòa ở n=2²⁶

{table(["Kernel","p argmin B1","p argmin B2","p nhỏ nhất trong 5% ở cả hai","s fit B1","s fit B2","RMSE B1","RMSE B2"],rows)}

Ngưỡng 5% chỉ mô tả p sớm nhất gần hai cực tiểu quan sát, không là kiểm định bão hòa phần cứng. Ví dụ Blocked đổi argmin giữa hai block, trong khi Blelloch gần cực tiểu từ p=4. Để phân biệt “p cao hơn không giúp nhiều” với khả năng đảo thứ hạng, xem speedup gia tăng từng bước và quy tắc hai block. 

Fit Amdahl thực hiện theo (T_p/T_1=s+(1-s)/p), bình phương tối thiểu trên p đã thử, s giới hạn [0,1]. RMSE là sai số trên T_p/T_1. Đồng thời xuất (e_p=(1/S_p-1/p)/(1-1/p)) theo p, một hệ số tuần tự hiệu dụng. Không gán s hay e_p cho lượng code tuần tự đo được. Mô hình giả thiết chi phí và tốc độ worker đơn giản hơn OpenMP/WSL. Heterogeneous CPU, PASSIVE, tile và băng thông đều có thể làm đường đo lệch lý tưởng. [Fit và điểm gần cực tiểu](tables/amdahl_and_saturation.csv) · [Giao hai block](tables/scaling_plateau.csv) · [p liền kề](tables/scaling_increments.csv) · [Amdahl](https://doi.org/10.1145/1465482.1465560).

## So sánh công bằng

TN02/TN03 xếp các kernel song song cùng n,p, B mặc định. TN10 ghép Par3/Fused cùng retention. Hướng giữa hai block cần đi cùng điều kiện Gap/CV, IQR và khoảng giao median trước khi đưa ra khuyến nghị. Nhóm kích thước lớn có thể hợp với Blocked hoặc Blocked-opt tùy n,p, còn Seq thường phù hợp workload nhỏ dưới PASSIVE. Cột `robust_leader` chỉ xuất tên nếu một kernel thắng chắc tất cả thành viên trong nhóm đã so. [Thứ hạng](tables/ranking_groups.csv) · [Độ nhạy thứ hạng](tables/ranking_sensitivity.csv).
""")


def optimization():
    defs=[
        ("step_v1_tiling","V1 vs V0 · thay cả hình học và đường điều phối"),
        ("step_v2_padding","V2 vs V1 · padding"),
        ("step_v3_pragma","V3 vs V2 · pragma SIMD"),
        ("step_v4_private_offsets","V4 vs V3 · offset riêng"),
        ("step_v5_double_buffer","V5 vs V4 · đệm kép"),
        ("drop_tiling","V5 vs no_tiling"),
        ("drop_padding","V5 vs no_padding"),
        ("drop_pragma","V5 vs no_simd_pragma"),
        ("drop_private_offsets","V5 vs no_private_offsets"),
        ("drop_double_buffer","V5 vs no_double_buffer (nguồn V4)"),
        ("v5_vs_original","V5 vs Blocked-opt gốc"),
        ("v5_vs_v0","V5 vs Blocked"),
    ]
    b=csv("block_choice")
    btab=[]
    for (n,pn),rows in sorted(group_rows(b,"n","p").items(),key=lambda kv:tuple(map(int,kv[0]))):
        r=rows[0]
        btab.append([n2(n),pn,n2(r["best1_B"]),n2(r["best2_B"]),n2(r["bestp_B"]),
                     len(rows)-count(rows,"B_excluded_by_robust_test")])
    out("OPTIMIZATION_ANALYSIS",f"""
# Đánh giá tối ưu và kích thước tile

V0–V5 là một chuỗi thay thiết kế. Các biến thể no_* hỏi một câu khác, tức bỏ một cơ chế trong bối cảnh V5. Tương tác giữa các kỹ thuật khiến hai tập so có thể cho hướng khác nhau. Bảng dưới dùng S=T comparator/T candidate và giữ đầy đủ chín tọa độ của mỗi cặp. Dòng bước V5/V4 và leave-one-out no_double_buffer trỏ cùng nguồn V4, không đếm như hai bằng chứng độc lập. [Tỷ lệ và nguồn](tables/matched_ratios.csv).

{comparison_table([comparison_row("TN05",metric,title) for metric,title in defs])}

- **Tiling.** Giới hạn B thay lượng input có khả năng ở cache và số vòng đồng bộ. V1 vs V0 còn đổi phạm vi scan thành nhiều tile và carry giữa tile, không phải tác động sạch của locality. V5 vs no_tiling kiểm tra bỏ tiling trong thiết kế V5. Kết quả hỗn hợp không ủng hộ “tiling luôn nhanh hơn”.
- **Padding.** Scratch bắt đầu căn 64 byte. Padding tách các ô của worker so với mảng liền kề. Biến thể này cũng đổi layout và đơn vị tải, nên số đo không tách phần chi phí false sharing. Biến động lớn của no_padding ở một tọa độ làm kết luận thiếu chắc chắn ở chính điểm đó.
- **SIMD.** Phép reduce tổng dùng SIMD; vòng ghi prefix địa phương vẫn có phụ thuộc giá trị trước. `vpaddq` YMM ở V5 và no_simd_pragma cho thấy compiler vector hóa cả hai biến thể ở worker đã build. Do đó thử nghiệm phân biệt chỉ thị pragma trong cấu hình hiện tại. [Kiểm tra assembly](tables/assembly_checks.csv).
- **Offset riêng.** Đọc p tổng trên mỗi worker thay single/shared_offsets và barrier công bố. Đánh đổi work O(p²) mỗi tile lấy ít đồng bộ global hơn. V5 so no_private_offsets và V4 so V3 dùng lân cận code khác, giải thích tại sao lợi ích không được quy cho riêng một phép đọc.
- **Đệm kép.** Nếu private offset vẫn dùng một buffer thì cần đợi mọi reader trước khi ghi lượt kế. Double buffer giảm barrier vòng lặp với chi phí bộ nhớ scratch nhỏ O(p). Hướng có lợi ở nhiều điểm nhưng không đủ dữ liệu để gán một hệ số chung cho mọi p/n.
- **V5 với Blocked-opt gốc.** Cả hai có cùng ý tưởng tổng khối, offset riêng và hai buffer, nhưng scratch, căn lề và codegen khác. Đối chứng là so hiện thực, không là một phép ablation độc lập. [Mẫu V5]({SRC}/experiments_v2/src/tiled.inc) · [Kernel gốc]({SRC}/src/scan.c).

{plot("TN05_ablation","Ablation TN05 cho V5")}

## B so với mặc định

{table(["n","p","B nhỏ nhất thời gian B1","B nhỏ nhất thời gian B2","B nhỏ nhất pooled","Số B chưa bị trội /12"],btab)}

Một B “chưa bị trội” chưa có một B khác nhanh chắc hơn theo IQR, hai median và chất lượng. Nó không phải khẳng định tương đương thống kê. Ưu tiên tập B và báo cả kích thước tile Bp, số tile, tail và độ loãng thread. n=2²⁶, p=4 minh họa ba B argmin khác nhau giữa hai block và pooled. Quy tắc tránh chọn cấu hình đẹp bằng một median. [Tập B và comparator](tables/block_choice.csv).

{plot("TN07_block_size","B nhỏ, B mặc định và B lớn theo hai block")}
""")


def stability():
    quality=sum(flag(r,"quality_ok") for r in PAIRS)
    high=[r for r in PAIRS if flag(r,"gap_over25")]
    owner=[r for r in csv("stability_groups") if r["view"]=="independent" and r["dimension"]=="tn"]
    worst=[[r["tn"],r["algo"],n2(r["n"]),r["threads"],n2(r["block"]),f(1000*float(r["median1_s"])),
            f(1000*float(r["median2_s"])),p(r["gap"]),r["measure_id"]]
           for r in sorted(high,key=lambda r:-float(r["gap"]))[:8]]
    by_rank=[]
    for (tn,scope),rows in sorted(group_rows(csv("ranking_sensitivity"),"tn","scope").items()):
        by_rank.append([tn,scope,len(rows),count(rows,"rankable"),count(rows,"winner_flipped"),count(rows,"original_winner_removed")])
    show={("TN03","self","blocked"),("TN05","drop_private_offsets","v5"),("TN09","bind_false","blocked_opt"),
          ("TN10","fused_vs_par3","fused")}
    sense=[[r["tn"],r["metric"],r["algo"],r["scope"],r["N"],f(r["Sp_median"]),r["rank_flips"],r["ratio_gap_over25"]]
           for r in SENS if (r["tn"],r["metric"],r["algo"]) in show]
    timing=csv("timing_windows")
    change=sum(float(r["signed_drift"])>0 for r in high)
    n_dist=[r for r in csv("stability_groups") if r["view"]=="independent" and r["dimension"]=="n"]
    by_n=max(n_dist,key=lambda r:int(r["high_gap"])/int(r["distinct_sources"]))
    all_gaps=sorted(float(r["gap"]) for r in PAIRS)
    out("STABILITY_ANALYSIS",f"""
# Độ bất định và độ nhạy của kết luận

Tập chính dùng đủ 21.420 rep hợp lệ trên 1.071 nguồn. Median, mean, SD mẫu, CV, Q1/Q3 nội suy inclusive, IQR, min/max được tính riêng cho từng block và pooled trực tiếp từ 20 rep. Gap so hai median và signed drift giữ chiều block 2 chia block 1. Khoảng IQR mô tả phân tán trong process, còn khoảng hai median và sensitivity envelope mô tả thay đổi giữa hai block quan sát. Hai block không đủ để làm CI tổng quát cho nhiều máy/ngày. [Thống kê từng cấu hình](tables/logical_timings.csv).

**{len(high)}/{len(PAIRS)} nguồn có Gap >25%** ({len(high)/len(PAIRS):.2%}). Median Gap toàn lưới {p(st.median(all_gaps))}, P90 nearest rank {p(all_gaps[math.ceil(.90*len(all_gaps))-1])}. {sum(flag(r,'cv_any_over20') for r in PAIRS)} nguồn có ít nhất một block CV>20%, {sum(int(r['cv_over20']) for r in timing)} block vượt CV. Có {quality} nguồn thỏa cả Gap lẫn hai CV. Trong {len(high)} nguồn Gap cao, {change} nguồn có median block 2 cao hơn. Gap thấp vẫn có thể đi cùng CV cao. Những điểm này được giữ trong mọi bảng kết quả chính. [Nguồn Gap cao](tables/high_gap_sources.csv) · [Tổng hợp](tables/stability_groups.csv).

{table(["TN sở hữu nguồn","Nguồn","Gap >25%","CV cao ở ít nhất 1 block","Qua cả hai","Gap median","Gap P90"],
        [[x["value"],x["distinct_sources"],x["high_gap"],x["high_cv"],x["quality_ok"],p(x["median_gap"]),p(x["p90_gap"])] for x in owner])}

TN04/TN08 toàn alias nên không tạo cột nguồn sở hữu mới. [Coverage theo TN](tables/coverage_by_TN.csv) ghi tỷ lệ trên yêu cầu logic cho từng TN. Trong nhóm kích thước trên toàn tập nguồn, tỷ lệ cao nhất ở n={n2(by_n['value'])} với {by_n['high_gap']}/{by_n['distinct_sources']}. So n/p/B chung toàn tập có hiệu ứng thành phần vì các họ kernel và lưới khác nhau; nên đối chiếu nhóm con từ bảng đầy đủ. Repo xuất cả phân bố theo n, p, B, algorithm, bind và TN với số mẫu mỗi ô. Giá trị B mặc định ở kernel không dùng B là metadata và không phải yếu tố can thiệp. [Phân bố](tables/stability_groups.csv).

{plot("stability","Phân bố Gap theo nguồn độc lập và TN sở hữu")}

## Các độ lệch lớn

{table(["TN","Kernel","n","p","B","B1 ms","B2 ms","Gap","measure_id"],worst)}

Các điểm cực đoan gồm cả Copy và scan, tạo bằng chứng về độ nhạy trong điều kiện đo. Có {sum(int(r['near_8ms']) for r in timing)} rep trong cửa sổ 8 ms ±0,15 ms và {sum(int(r['near_16ms']) for r in timing)} quanh 16 ms ±0,15 ms. Đây là số đếm mô tả, vì median bình thường của một kernel cũng có thể rơi vào cửa sổ. Tần suất không chứng minh lượng tử scheduler Windows. Telemetry host/guest ở cấp phiên có độ phân giải thô hơn nhiều rep và gồm cả tải của benchmark. Nhật ký hiện tại không có phép đo bộ đếm cache/cycles hay per-rep context switches đủ để định nguyên nhân cho các điểm này. [Cửa sổ timing](tables/timing_windows.csv) · [Audit process](tables/process_audit.csv).

## Thứ hạng hai block

{table(["TN","Phạm vi","Nhóm gốc","Nhóm còn ≥2 kernel","Đổi leader","Mất ≥1 leader ban đầu"],by_rank)}

TN02/TN03 xếp các scan song song cùng n,p. TN10 so Fused và Par3 cùng n,p,retention. Khi lọc chỉ để kiểm tra độ nhạy, một số nhóm có thể mất leader ban đầu hoặc không còn đủ kernel. Do đó giảm số lần đổi thứ hạng không đồng nghĩa toàn lưới trở nên ổn định hơn. [Nhóm và thứ hạng](tables/ranking_sensitivity.csv) · [Tất cả cặp đảo hướng](tables/ranking_pairs.csv).

## Độ nhạy của speedup và lợi ích

{table(["TN","Baseline/contrast","Kernel","Tập mô tả","Cặp","Median S pooled","Đổi dấu","Gap tỷ lệ >25%"],sense)}

Tập Gap≤25% đòi cả hai đầu của cặp qua Gap. Tập Gap/CV còn đòi CV≤20% trong từng block ở cả hai đầu. Các điểm này được chọn từ dữ liệu hiện có, vì vậy median khác nhau có thể do đổi thành phần mẫu. Với Blocked self, median nhạy với việc giữ điểm Gap cao. Với lợi ích Fused/Par3, hướng giữ nguyên từ toàn lưới tới các tập con dù tỷ lệ từng điểm có thể dịch đáng kể. Nhóm private offsets giữ cùng hướng nhưng mức median thay đổi qua tập con. Vì tỷ lệ giữa hai thời gian có thể dao động dù từng thời gian qua Gap, báo `ratio_gap`, hai S và sensitivity envelope song song. [Độ nhạy toàn bộ chỉ số](tables/sensitivity.csv) · [Cặp và envelope](tables/matched_ratios.csv).
""")


def tn06():
    calibration=csv("tn06_calibration")
    ca=[[("Hiệu chỉnh" if i<2 else "Xác nhận"),r["p"],p(r["H1"]),p(r["H2"]),p(r["gap_v5"]),p(r["gap_instrumented"]),
         p(r["max_cv"]),"Cục bộ đạt" if flag(r,"pass_local") else "Trượt"] for i,r in enumerate(calibration)]
    pilot=[[r["method"],r["N"],p(r["min_H"]),p(r["max_H"]),r["in_0_5"],p(r["max_cv"]),p(r["max_gap"])]
           for r in csv("tn06_review01_methods")]
    res=[[r["method"],r["phase"],r["pass_resolution"]+"/"+r["N"],f(1e6*float(r["median_min_s"]))+"–"+f(1e6*float(r["median_max_s"])),
          f(1e6*float(r["floor_min_s"]))+"–"+f(1e6*float(r["floor_max_s"]))] for r in csv("tn06_review01_resolution")]
    noise=[[r["design"],p(r["min_p90"]),p(r["max_p90"]),r["p90_passes"]+"/"+r["N"],p(r["max_abs_per_call_drift"])]
           for r in csv("tn06_noise01_ranges")]
    out("TN06_FINAL_STUDY",f"""
# TN06 · Nghiên cứu giới hạn đo thời gian pha

**Kết quả cuối.** Chuỗi kiểm chứng chưa chứng minh được sai lệch của phép đo pha nằm trong biên chấp nhận. Original instrumentation chưa nghiệm thu. Review01 NO-GO tại 4/4 tọa độ. Noise Study kết thúc do futility sau phiên 1/6. M3 chưa được mở kiểm chứng và 15 cấu hình TN06 chính thức không có timing. Kết luận này tách khỏi Combined và từ chối suy diễn tỷ trọng thời gian từng pha của V5.

## V5 có instrumentation và xác nhận

Mục tiêu ban đầu là phân biệt reduce, barrier, offset và scan trên từng tile. M1 dùng cùng cấu trúc V5, chèn 5 lần đọc timer/tile/thread và 2 lần mỗi thread quanh toàn vùng thân. Timer sát barrier có thể thay đổi lúc tới barrier. Cộng dồn và giữ timestamp qua lời gọi thay đổi codegen. Với n=2²⁰ và mặc định B, probe cô lập ước lượng 42 lần đọc/thread ở p=4, 12 ở p=16. Median probe trước là 24,37 ns và 28,83 ns mỗi lời gọi, tương ứng khoảng 1,024 và 0,346 µs mỗi thread, chưa tính tương tác khi gọi trong kernel. [Source worker]({SRC}/experiments_v2/src/tiled.inc) · [Probe và assembly chẩn đoán](../tn06_reviews/20261209T031518Z/TN06_FOLLOWUP_REPORT.md).

Hai lượt hiệu chỉnh/xác nhận mỗi lượt 80 rep và 16 warm-up tại p=4/16. H là tỷ lệ median instrumented/V5 cùng block trừ 1. Điều kiện cũ kiểm tra Gap/CV cả hai biến thể, H không âm và độ lệch H ≤10 điểm phần trăm.

{table(["Lượt","p","H B1","H B2","Gap V5","Gap đo pha","CV cao nhất","Gate"],ca)}

Phiên xác nhận có binary giống phiên trước, nhưng p=16 đổi từ H âm sang đạt cục bộ. p=4 có một rep gần 1,96 ms trong khi phần còn lại khoảng 0,47–0,62 ms, cùng lúc tổng khoảng barrier ở các thread tăng. Chênh lệch quan sát được không xác định nguyên nhân độc nhất. Khoảng barrier bao gồm chờ đến đồng bộ và lập lịch. So hai process liền nhau không phải đo đồng thời. [Dữ liệu hiệu chỉnh](tables/tn06_calibration.csv) · [Raw phase chẩn đoán](../tn06_reviews/20261209T031518Z/phase-diagnostics.csv).

## Redesign M0–M4 và review01

M0 dùng V5, M1 giữ instrumentation cũ. M2 lấy mẫu nửa tile và đo bốn khoảng, M3 lấy cùng tập tile với ba mốc cho hai nhóm. M4 dùng đường worker M2, giữ ghi record và lời gọi gián tiếp nhưng target clock là hàm trả hằng. So M4/M0 vẫn bao gồm thay đổi codegen, nhánh, store và dao động giữa process. So M2/M4 không phân rã cộng được thành “chi phí timer thuần”.

Review01 gồm 80 process, 800 rep và 160 warm-up tại n=2²⁰,2²³ và p=4,16. Hai phiên đủ dữ liệu và verify không mở gate. Tổng hợp pre-scan của M2 cộng reduce/barrier/offset trong cùng record tile/thread, lấy mean trong rep rồi median theo block. M3 dùng trực tiếp khoảng pre-scan với cùng thứ tự tổng hợp. Không cộng ba median pha của M2. [Giao thức review01](../tn06_redesign/PROPOSED_PROTOCOL.md) · [Báo cáo chính thức review01](../tn06_redesign/evidence/pilot-review01/TN06_REVIEW01_RESULTS.md).

{table(["Cách đo","Block","H min","H max","Block trong [0%,5%]","CV max","Gap max"],pilot)}

{table(["Cách đo","Khoảng thời gian","Qua độ phân giải","Median µs min–max","Ngưỡng µs min–max"],res)}

Offset M2 ngắn hơn ngưỡng 20× clock floor tại cả 16 block. Hai nhóm M3 qua độ phân giải 32/32 nhưng vẫn cần ổn định và mức can thiệp chấp nhận được. Kiểm tra chéo M2/M3 đạt 23/32, gồm 12/16 pre-scan, 11/16 scan. Chênh phần tỷ trọng nhỏ có thể cùng xuất hiện với chênh median lớn, vì chuẩn hóa tỷ trọng có thể che dịch chuyển đồng đều của hai nhóm. M4 dao động −26,55% đến +86,22%, nên bỏ lời gọi clock thật không đủ để khôi phục một đối chứng ổn định trong những phiên này. [Tổng hợp từng phương pháp](tables/tn06_review01_methods.csv) · [Độ phân giải](tables/tn06_review01_resolution.csv) · [So nhóm](tables/tn06_review01_groups.csv).

## A/A Noise Study

A và B cùng gọi đúng hàm V5. D0 dùng process độc lập, D1 dùng cùng process với hai nửa, D2 xen kẽ từng cặp, D3/D4 dùng batch 8/32. Batching tái sử dụng mảng và runtime, nên phải kiểm tra cả P90 lẫn thay đổi median per-call. Thiết kế dự kiến 6 phiên trên 3 ngày. Quy tắc dừng sớm cho phép loại ứng viên khi một điều kiện từng phiên đã trượt.

{table(["Thiết kế","P90 nhỏ nhất","P90 lớn nhất","Tọa độ qua P90 5%","Max lệch per-call tuyệt đối vs D2"],noise)}

Phiên 1 có 224 process, 480 cặp, 960 cửa sổ. D2/D3/D4 trượt P90 ở cả bốn tọa độ, nên trạng thái `EARLY_STOP_FUTILITY` có 1/6 phiên, không có CI tạm hoặc kết quả 6 phiên. D3/D4 còn có điểm per-call đổi quá ngưỡng 10%, phù hợp với việc batching có thể đổi workload quan sát. Các con số P90 được tính lại từ 24 cặp mỗi tọa độ/thiết kế và khớp JSON quyết định. CSV checkpoint lịch sử dùng lại tên `p90_abs` cho cờ nên bảng phân tích lấy JSON và tái tính từ paired ratios. [Quyết định gốc](../tn06_noise_study/evidence/aa-noise01/AA_DECISION.json) · [P90 đã tái tính](tables/tn06_noise01.csv).

{plot("TN06_noise","P90 của A/A theo thiết kế và tọa độ trong phiên 1")}

## Kết luận được phép và hướng Linux native

**Đã kiểm tra được.** Chi phí đọc timer có quy mô hữu hạn qua probe. Thay cách đo có thể giữ đủ độ phân giải cho pre-scan và scan. Dữ liệu tại phiên A/A đã chạy phủ định khả năng đáp ứng quy tắc 5% của cả ba ứng viên theo giao thức này. Dừng sớm là quyết định hợp lệ ngay khi điều kiện bắt buộc đã trượt.

**Chưa định lượng được.** Tỷ trọng reduce/barrier/offset/scan của V5 nguyên gốc, phí do timer thuần, chi phí scheduler, codegen và cache tách rời. A/A giữa các nhãn không có instrumentation chỉ kiểm tra độ nhiễu của cách đo đã chọn. Nó không ước lượng riêng hiệu ứng của M3. Kết quả không xác định WSL2 là nguyên nhân duy nhất.

**Nghiên cứu tiếp.** Linux native cần giao thức và Run ID riêng, kiểm tra cùng compiler/source, policy, topology, AC, bộ đếm khả dụng rồi làm A/A trước. Vượt A/A mới đánh giá M3 với đối chứng cùng coarse worker và biên can thiệp đã khóa. So giữa môi trường cần phép đối chứng có kiểm soát; không gộp tỷ lệ với Combined. [Đề xuất native và M3](../tn06_noise_study/M3_MEASUREMENT_PROPOSAL.md).
""")


def audit_report():
    cover_table=table(["TN","Logic","Nguồn thuộc TN","Alias","Nguồn phân biệt trong TN","Trạng thái"],
        [["TN01","2 suite","—","—","—","Đạt correctness"]]+
        [[r["tn"],r["logical"],r["own_sources"],r["alias_rows"],r["distinct_sources"],"Đủ phạm vi Combined"] for r in COVER]+
        [["TN06","15 ngoài Combined","15 chưa đo","0","0 đã đo chính thức","Chưa nghiệm thu"]])
    failures=len(csv("legacy_baseline_exceptions"))
    tests=AUDIT["output_verified"]
    out("DATA_INTEGRITY_AUDIT",f"""
# Kiểm toán dữ liệu Combined và các hồ sơ TN06

Run `{RID}` vượt xác minh chỉ đọc của runner gốc. Hàm verify kiểm tra manifest/schema, protocol/matrix, các hash nguồn/binary, lịch, từng stdout và bản ghi accepted, và so các export với bảng tái tạo. Phân tích độc lập tái tính descriptive statistics và đối chiếu export, đồng thời kiểm tra lại khóa thực thi và baseline phù hợp theo từng TN. [Receipt chi tiết](tables/audit.json) · [Manifest gốc]({R}/manifest.json).

## Kết quả về tính đầy đủ và provenance

Đủ 1.071 nguồn, 2.142 measure/block, 21.420 rep, 4.284 warm-up, 1.423 yêu cầu logic. Có đúng 2.142 attempt đã bắt đầu và được chấp nhận. Mọi rep đúng index 0…9 theo khóa nguồn/block, cùng attempt, dương hữu hạn. So stdout với digest và parse lại trước khi chấp nhận. Tất cả process exit 0, đúng team, không major fault timed, không đổi swap counters và không vượt timeout. Kiểm tra RAM trước cấp phát, RAM khả dụng nhỏ nhất {AUDIT['min_ram_bytes']/2**30:.3f} GiB, peak RSS lớn nhất {AUDIT['max_rss_kib']/2**20:.3f} GiB, tổng elapsed các process {AUDIT['elapsed_s']:.2f} giây. Fresh build được kiểm toán qua log có sẵn, không build hoặc benchmark lại trong bước này. [Từng process](tables/process_audit.csv) · [Raw]({R}/summary/raw.csv).

TN01 xác nhận {tests['legacy']['summary']} và {tests['extended']['summary']}. Driver kiểm tra từng phần tử ở hai mốc chính đã khóa, compaction kiểm count mỗi rep. Đây là xác minh guard của phép đo và kết quả đã ghi, không phải chạy lại tính đúng. Với dữ liệu này, 1000n vẫn nằm trong miền int64, giúp phép cộng chính xác khi thay thứ tự. [Driver]({SRC}/experiments_v2/src/bench.c) · [Log suite]({R}/tests).

{cover_table}

Ma trận V3 đầy đủ 1.438 logic, 1.086 nguồn và 352 alias. Loại riêng 15 nguồn TN06 theo phạm vi không làm giảm số alias. Khóa gồm kernel hiệu dụng, n/p, B có ý nghĩa, retention, seed, wait/bind/places, timing scope và affinity probe. Các alias giữ đúng `measure_id` và block trong cùng run. TN05 có 108 yêu cầu nhưng 99 nguồn phân biệt trong TN vì có reuse nội bộ. TN04/TN08 toàn reuse, không cộng 60/95 như nguồn độc lập bổ sung. [Ma trận khóa]({R}/protocol/FINAL_EXPERIMENT_MATRIX_V3.csv) · [Ánh xạ đầy đủ](tables/alias_map.csv).

## Baseline và sai khác ở lớp export

| TN | Baseline hoặc tiêu điểm so sánh |
|---|---|
| TN01 | Tham chiếu tuần tự cho output và count, không timing baseline |
| TN02/TN03 | Seq cùng n và self p=1 cùng kernel. So omp_scan giữ nhãn scratch trong timer |
| TN04 | Cùng kernel n=w, p=1, w=n/p. Ghép các nguồn sẵn có qua TN04 |
| TN05 | Cặp Vj/Vj−1, V5 so leave-one-out hoặc gốc tại cùng n,p |
| TN06 | Chỉ các baseline trong từng run hiệu chỉnh/đối chứng riêng |
| TN07 | Blocked-opt B=32768, cùng n,p, block |
| TN08 | Copy cùng n,p và block; mô hình lưu lượng báo riêng |
| TN09 | false cùng thuật toán, n,p, block và chế độ probe, so phụ close |
| TN10 | Seq cùng n/retention, self p=1, Fused/Par3 cùng p để xét thuật toán |

Bộ bảng mới có 2.229 so sánh ghép baseline (kể cả cặp đồng nhất để kiểm tra đường tham chiếu). Không thiếu baseline trong tập so sánh định nghĩa ở đây. Baseline trong trường hợp thao tác hay thuật toán khác nhau được diễn giải theo đúng timing scope thực tế. Đây là các phép đối chiếu có thể chia sẻ nguồn, không phải số lần chạy độc lập. [Baseline coverage](tables/baseline_coverage.csv) · [Cặp đã ghép](tables/matched_ratios.csv).

**Giới hạn export gốc.** {failures} ô self trong logical statistics TN07 thuộc 165 yêu cầu B khác mặc định × ba cách tóm tắt tham chiếu p=1 mà không khóa cùng B. Chúng không dùng trong phân tích. So B mặc định cùng p hợp lệ và tính lại từ raw. Cột `baseline_missing_reason` export vốn mô tả thiếu Seq chung, không phải định nghĩa tất cả baseline TN. Giữ nguyên file gốc. [Danh sách ngoại lệ export](tables/legacy_baseline_exceptions.csv).

**TN06 CSV checkpoint.** Cột `p90_abs` ở session CSV của noise01 lưu cờ vì trùng tên với đại lượng. JSON giữ giá trị số, và tái tính nearest rank từ paired ratios khớp từng ô. Bảng mới dùng hai cột `p90_abs` và `pass_p90_abs`. Không đổi quyết định hoặc dữ liệu gốc. [P90 tái tính](tables/tn06_noise01.csv).

## Tái lập và kiểm tra bất biến

GCC {AUDIT['compiler']}, flags `{AUDIT['flags']}`. Công cụ đọc và xuất có thể chạy lại mà không cần executable benchmark. Bộ verify đã đối chiếu 41 file hồ sơ TN06 followup, 360 file review01 và 916 file noise01 theo checksum, đồng thời verify 8/8 block mỗi lượt profiling và 64/64 của xác nhận workload lớn. Dữ liệu xác nhận khác Run ID không dùng thay baseline Combined. SHA-256 toàn bộ 8.635 file Combined được đối chiếu với inventory cũ, và bản báo cáo cuối kỳ được đối chiếu trước/sau phân tích. [Receipt bảo toàn](tables/preservation.json).
""")


def main_report():
    s10=comparisons("TN10","fused_vs_par3")
    s3=comparisons("TN03","self",True)
    main_table=comparison_table([comparison_row("TN02","seq","TN02 >1 luồng vs Seq",True),
        comparison_row("TN03","self","TN03 >1 luồng vs self",True),comparison_row("TN04","weak","TN04 weak p>1",True),
        comparison_row("TN05","drop_private_offsets","TN05 V5 vs bỏ offset riêng"),
        comparison_row("TN07","default_B","TN07 B khác vs mặc định"),
        comparison_row("TN08","copy","TN08 scan vs Copy"),comparison_row("TN09","bind_false","TN09 đóng/gắn trải vs false"),
        comparison_row("TN10","fused_vs_par3","TN10 Fused vs Par3")])
    out("FULL_ANALYSIS_REPORT",f"""
# Báo cáo phân tích Combined V3 và TN06

Nghiên cứu thực nghiệm WSL2 kết thúc tại `{RID}` và ba bước kiểm chứng TN06 đã lưu. Câu hỏi trung tâm là hiệu quả của các cách tính prefix/compaction theo kích thước, đội luồng và tối ưu, cùng độ bền của kết luận khi đổi block. Bằng chứng mạnh nhất là lợi ích Fused so Par3 trong phạm vi lưới. Việc thêm luồng, tối ưu riêng hay đổi affinity phụ thuộc n, p, baseline và biến động. [Tổng kết bằng chứng](RESEARCH_FINDINGS.md).

## Thiết kế và dữ liệu

Combined chứa 1.071 nguồn, 1.423 yêu cầu logic, 352 alias, 2.142 process/block và 21.420 rep. WSL2 i5-12500H, 16 vCPU, GCC 15.2, kernel và cgroup ghi trong manifest. OpenMP PASSIVE, spread và places threads làm nền. Seed dữ liệu cố định, hai lịch có seed xáo trộn riêng, hai warm-up mỗi process. So sánh chung theo tọa độ trong cùng block giảm rủi ro so chéo thời điểm nhưng không bảo đảm hai process có cùng cache, nhiệt độ hay lịch CPU. [Giao thức niêm phong]({R}/protocol/EXPERIMENT_PROTOCOL_V3.md) · [Kiểm toán](DATA_INTEGRITY_AUDIT.md).

## Công thức và cách kết luận

| Đại lượng | Công thức và phạm vi |
|---|---|
| Timing mô tả | Median, mean, min/max, SD mẫu, CV=SD/mean, Q1/Q3 inclusive và IQR=Q3−Q1 |
| Pooled | Median trực tiếp của 20 rep. Không lấy trung bình hai median |
| Gap và drift | max(M1,M2)/min(M1,M2)−1 và M2/M1−1 |
| Speedup trong block | T_baseline/T_kernel từ cùng block. Pooled ratio dùng hai pooled median |
| Efficiency | S/p của team thực tế. Seq baseline và self baseline có ý nghĩa khác |
| Parallel cost | p×Tp−T_self,1, đơn vị team-giây. Không dùng làm CPU time |
| Weak scaling | T_algo(w,1)/T_algo(pw,p), w=n/p. Relative aggregate throughput=p×weak efficiency |
| Throughput | n/T phần tử đầu vào/s, retention dùng count để báo đầu ra. TN08 báo thêm 16n/T GB/s thập phân |
| Envelope giữa block | [min(Tbase)/max(Tkernel), max(Tbase)/min(Tkernel)], khoảng mô tả |
| Tỷ lệ lợi ích tối ưu | T_variant/T_target tại cùng n,p và block, lớn hơn 1 nghĩa target nhanh hơn |

“Nhanh chắc” yêu cầu cả hai nguồn qua Gap≤25% và CV từng block≤20%, median cùng hướng trong hai block, max median ứng viên nhỏ hơn min median đối chứng, và IQR tách cùng hướng trong mỗi block. So sánh không đạt ngưỡng mô tả này vẫn giữ số đo và mô tả hướng quan sát, không xếp nhóm “thắng chắc”. Aliases giữ cùng nguồn. Không tạo p-value hoặc CI từ 20 rep như 20 lần thử độc lập. [Quy tắc gốc](../docs/UNCERTAINTY_ANALYSIS_PLAN.md) · [Bảng theo nguồn](tables/source_pairs.csv).

## Kết quả chính

{main_table}

Fused có median nhanh hơn Par3 ở {count(s10,'faster_both')}/{len(s10)} điểm trong cả hai block, {count(s10,'robust_faster')}/{len(s10)} điểm đạt tiêu chí mạnh. Cải tiến gồm giảm mảng trung gian và lượt truy cập, nhưng mức tăng tốc so với Seq còn tùy n, p và retention. Mô hình byte giải thích hướng cơ chế, còn số đo DRAM hoặc chi phí nhánh cụ thể chưa có. Strong scaling có {sum(float(x['Sp'])<1 for x in s3)}/{len(s3)} pooled self dưới 1, nên tăng p không đồng nghĩa tăng tốc. Phân tích theo thuật toán tách kết quả khỏi dự đoán Amdahl, cache và băng thông. [TN01–TN10](PER_EXPERIMENT_ANALYSIS.md) · [So sánh thuật toán](ALGORITHM_COMPARISON.md) · [Tối ưu](OPTIMIZATION_ANALYSIS.md).

## Độ bất định

200/1.071 nguồn vượt Gap 25% vẫn nằm trong kết quả chính. Các bài kiểm tra độ nhạy điều kiện cả baseline lẫn target, và kiểm tra thứ hạng chỉ trong nhóm có cùng n,p tương thích. IQR trong process không thay được biến động giữa block. Chênh tự thân của M0 ở TN06, tần suất cửa sổ 8/16 ms và telemetry chỉ hỗ trợ phát hiện giới hạn kiểm chứng, không nhận diện một nguyên nhân host duy nhất. [Báo cáo độ bất định](STABILITY_ANALYSIS.md).

## Kết thúc TN06

Instrumentation và redesign chưa nghiệm thu. Noise Study `EARLY_STOP_FUTILITY` tại phiên 1/6 sau đủ 480 cặp hợp lệ của phiên. Quy tắc predeclared loại D2/D3/D4 do P90 vượt giới hạn ngay phiên đầu. Chưa mở kiểm chứng M3 và không suy ra thời gian từng pha V5. Đây là kết quả nghiên cứu về giới hạn phép đo trong thiết kế hiện có. [Nghiên cứu TN06](TN06_FINAL_STUDY.md).

## Phạm vi và sử dụng

Bảng đo trực tiếp ghi elapsed, output guard và team. Mô hình work/span, traffic logic, đệm kép và vectorization dựa trên source/assembly. Quy kết riêng cache miss, thời gian chờ, từng core vật lý hoặc DRAM vẫn là giả thuyết khi telemetry thiếu. [Giới hạn](THREATS_TO_VALIDITY.md) · [Kế hoạch cập nhật báo cáo](REPORT_UPDATE_PLAN.md).
""")


def static_reports():
    out("EXECUTIVE_SUMMARY",f"""
# Tóm tắt kết quả V3

**Chốt dữ liệu WSL2 tại Combined `{RID}`.** Kiểm toán đủ 1.071 nguồn, 2.142 block, 21.420 rep, 1.423 yêu cầu logic, 352 alias. TN01 đạt hai suite. 200 nguồn vượt Gap 25% và vẫn nằm trong tập chính. [Kiểm toán](DATA_INTEGRITY_AUDIT.md).

**Bằng chứng hiệu năng mạnh nhất nằm ở compaction.** Fused thắng Par3 ở cả hai median block tại 108/108 tọa độ, với 76/108 đạt tiêu chí chắc. Median của các tỷ lệ pooled là 2,00×. Lợi thế không đồng nghĩa luôn vượt Seq, nhất là khi chi phí team chi phối ở n nhỏ. [So sánh và độ nhạy](tables/sensitivity.csv).

**Tăng luồng và chọn B cần điều kiện theo tọa độ.** TN03 có 100/200 cấu hình p>1 dưới self p=1 theo pooled. TN07 có 17 B khác mặc định nhanh chắc hơn và 40 chậm chắc trong 165 so sánh ngoài mặc định. Argmin B và p không cố định giữa hai block. [Amplification theo p](tables/amdahl_and_saturation.csv) · [Tập B](tables/block_choice.csv).

**Giá trị khoa học của TN06 là xác định giới hạn phép đo.** Hai nhóm M3 qua độ phân giải nhưng mức can thiệp chưa đủ ổn định. A/A dừng sớm 1/6 phiên vì cả ba ứng viên trượt ngưỡng P90. 15 cấu hình chính thức chưa đo. Không đưa tỷ trọng pha vào kết luận. [TN06](TN06_FINAL_STUDY.md).

Tập kết quả đã phân tích không làm đổi inventory 8.635 file của Combined. Bản báo cáo cuối kỳ được giữ nguyên để cập nhật ở một bước riêng. [Biên nhận SHA-256](tables/preservation.json) · [Kế hoạch cập nhật](REPORT_UPDATE_PLAN.md).
""")
    out("RESEARCH_FINDINGS", """
# Các kết luận nghiên cứu

## Kết luận từ phép đo

1. **Fusion là cải tiến nhất quán nhất trong lưới compaction.** Cả hai block giữ hướng Fused nhanh hơn Par3 trên 108 cặp, kể cả khi giữ hoặc chỉ khảo sát tập Gap thấp. Hiệu quả so Seq phụ thuộc retention, n và p. Tỷ lệ cao hơn không có nghĩa throughput cố định khi tăng tỷ lệ giữ. [Ghép cặp](tables/matched_ratios.csv) · [Retention](tables/compaction_retention.csv).
2. **Self scalability và vượt Seq là hai câu hỏi khác nhau.** Một kernel có work hoặc chi phí p=1 cao có thể tăng tốc nội tại mà vẫn chậm hơn Seq. Không dùng một đường speedup để trả lời cả hai. Bằng chứng ở TN03 thay đổi theo n và phép baseline. [TN03](PER_EXPERIMENT_ANALYSIS.md) · [Chẩn đoán Amdahl](tables/amdahl_and_saturation.csv).
3. **Độ nhạy B/p là kết quả cần báo.** Chênh giữa hai argmin B hoặc p làm giảm khả năng công bố một cấu hình tối ưu toàn lưới. Tập B chưa bị trội và p gần cực tiểu trong cả hai block hữu ích hơn mặc định chọn median nhỏ nhất. [Block size](tables/block_choice.csv) · [Plateau](tables/scaling_plateau.csv).
4. **Dữ liệu không ủng hộ một khuyến nghị binding chung.** Các so sánh với false đổi hướng ở nhiều tọa độ. Một số cải thiện đủ mạnh trong một điều kiện, nhưng mask guest chưa định danh điều phối host. [Tỷ lệ TN09](tables/matched_ratios.csv).
5. **Độ biến động là một đại lượng nghiên cứu.** Gap/CV không phải guard kỹ thuật. So sánh hai block và thay đổi tập Gap thấp cho thấy các kết luận về kernel thắng và ý nghĩa của nhiều tối ưu phải đặt điều kiện. [Độ nhạy](STABILITY_ANALYSIS.md).
6. **Không phân giải được timing pha TN06 ở biên đã duyệt.** Đủ timer resolution cho M3 là điều kiện cần. H, độ lặp lại và A/A cho thấy thiết kế hiện tại chưa đủ điều kiện. [Chuỗi kiểm chứng](TN06_FINAL_STUDY.md).

## Giải thích cơ chế có hỗ trợ từ nguồn

Fusion loại các pass trung gian và mảng phụ. Offset riêng và double buffer thay đổi số barrier và khối lượng offset. Assembly V5 và no_simd_pragma đều có vector reduction trong build V3, nên không gán mọi chênh lệch cho sự xuất hiện của SIMD. Seq có chuỗi cộng phụ thuộc nhưng ít overhead. Blelloch tuyến tính về work, song còn nhiều mức cây có barrier. Các điểm này giải thích được cơ chế khả dĩ và giúp dự đoán bối cảnh, không đo riêng số cycle trên từng cơ chế. [Nguồn và đối chứng](OPTIMIZATION_ANALYSIS.md) · [So sánh thuật toán](ALGORITHM_COMPARISON.md).

## Những giả thuyết còn mở

Cache locality, chia sẻ tài nguyên giữa vCPU, wake-up theo PASSIVE, thay đổi tần số, placement và tải Windows có thể cùng đóng góp. Dữ liệu V3 thiếu đối chứng native và bộ đếm phần cứng để định lượng riêng. Tỷ lệ 16n/T và copy là hiệu dụng, chưa xác nhận DRAM ceiling. Mẫu trên một máy không đủ để chuyển các khuyến nghị n,p,B sang máy khác. [Threats to validity](THREATS_TO_VALIDITY.md).
""")
    out("THREATS_TO_VALIDITY",f"""
# Giới hạn hiệu lực của kết quả

| Loại | Bằng chứng và giới hạn | Cách trình bày |
|---|---|---|
| Nội tại, thời gian | Hai lịch ngẫu nhiên và snapshot giúp giảm lệch thứ tự. Hai block serial cùng phiên vẫn chịu thay đổi nhiệt độ, xung, host có thể theo thời gian | So cùng block, báo drift và không ghép rep giữa attempt |
| Nội tại, nguyên nhân | Padding, tiling, offset và đệm kép có thể đổi codegen lẫn hành vi bộ nhớ. Ablation là thay đổi source ở một nền cụ thể | Phân biệt đo tỷ lệ và suy luận từ source/assembly |
| Đo lường | OMP timer đo wall-time. Allocation scratch omp_scan của GCC nằm trong scope, các khu vực khác setup ngoài timer | Ghi timing scope và tránh quy thành runtime API thuần |
| Giá trị cấu trúc | 16n/T là throughput quy đổi, mô hình 24n là lưu lượng logic. Thiếu hardware counters để xác minh DRAM/cache | Bảng riêng và không dùng như giới hạn băng thông tuyệt đối |
| Suy luận thống kê | 20 rep có cấu trúc nhóm theo process, alias cùng mẫu. Nhiều nhóm kích thước/thuật toán không có trọng số quần thể | Hai block, IQR, quy tắc bảo thủ, tập nhạy Gap/CV ghi mẫu số |
| Cỡ mẫu chọn lọc | Điểm nhanh nhất/B tốt nhất pooled là order statistic, tập Gap thấp được chọn sau đo | Báo cả hai block, tập chưa bị trội và thất bại |
| Dữ liệu đầu vào | int64, seed 2026, phân bố cụ thể, tỷ lệ giữ cố định, n phần lớn số mũ hai. In/out first touch cùng thiết kế | Kết luận chỉ cho miền đã thử, không suy sang dữ liệu skew/NUMA/kiểu khác |
| Ngoại tại | i5-12500H/WSL2, GCC 15.2, PASSIVE/spread. Mask guest không chỉ danh core vật lý. Thiếu Linux native đối chứng | Gắn điều kiện chạy cùng mọi bảng chính |
| TN06 và dừng sớm | Noise Study đủ phiên 1, trượt điều kiện bắt buộc. Không có 6 phiên hoặc CI theo ngày | Báo EARLY_STOP_FUTILITY theo scope, không ước lượng thời gian pha chính thức |

Theo lý thuyết Roofline, hiệu năng bị chi phối bởi năng lực tính toán và vận chuyển dữ liệu tùy mức cường độ tính toán. Dữ liệu scan này đủ để mô tả throughput hiệu dụng và các giả thuyết locality, chưa xác định roofline DRAM bằng counter. [Roofline](https://doi.org/10.1145/1498765.1498785) · [Bảng bandwidth](tables/bandwidth.csv).

RAM guard và paging được xác minh trên tất cả các đơn vị lưu. Chúng loại một số giải thích kỹ thuật khi tái đọc hồ sơ, nhưng không giúp xác định cache, xung hay preemption là nguyên nhân còn lại. Telemetry ở cấp phiên ghi cả tải của benchmark và sampler, độ phân giải ở cấp ms/s không phù hợp để quy kết từng rep ngắn. [Audit process và host](tables/audit.json).
""")
    out("REPORT_UPDATE_PLAN", """
# Kế hoạch cập nhật báo cáo cuối kỳ

Bản LaTeX và bản PDF hiện tại giữ nguyên trong bước phân tích. Chương 5 hiện có khung Môi trường, Strong, Block và App. Chương 6, tóm tắt và phụ lục dữ liệu chưa có nội dung tổng hợp V3. Bản PDF đã biên dịch có 32 trang và còn ngữ cảnh máy i5-1335U ở phần kiến trúc. Cần gắn số đo lịch sử đúng máy và ngày; số đo V3 dùng i5-12500H/WSL2 theo manifest. [LaTeX Chương 5](../../report/chapters/ch5_experiments.tex) · [PDF hiện tại](../../report/main.pdf).

| Vị trí | Nội dung đề xuất | Bằng chứng cần gắn |
|---|---|---|
| Tóm tắt | Nêu 1.071 nguồn Combined và kết quả Fused/Par3 | [Kết quả cuối](FINAL_RESULTS_SUMMARY.md) |
| Chương 1 | Xác định câu hỏi và bối cảnh i5-12500H/WSL2 V3, giữ hồ sơ i5-1335U riêng | [Manifest và integrity](DATA_INTEGRITY_AUDIT.md) |
| Chương 2–3 | Phân biệt work/span, lý tưởng Amdahl, traffic logic và hiệu dụng. Làm rõ phạm vi cơ chế cache/SIMD | [So sánh thuật toán](ALGORITHM_COMPARISON.md) · [Threats](THREATS_TO_VALIDITY.md) |
| Chương 4 | Cập nhật số block, số warm-up, team/output guard, compiler scratch và policy. Thay khuyến nghị median bỏ qua biến động bằng quy tắc V3 | [Báo cáo phương pháp](FULL_ANALYSIS_REPORT.md) |
| Chương 5 | Mở rộng mục môi trường, correctness, size/strong/weak, ablation, B, Copy, bind, compaction và độ bất định | [Phân tích từng TN](PER_EXPERIMENT_ANALYSIS.md) · [Thư mục hình và bảng](README.md) |
| Phạm vi và hạn chế | Ghi một câu rằng TN06 chưa nghiệm thu trong điều kiện nghiên cứu hiện tại. Giữ các lượt kiểm chứng và kết quả chi tiết trong hồ sơ riêng. Chỉ trích dẫn kết quả timing đã kiểm chứng trong báo cáo chính | [Hồ sơ TN06 riêng](TN06_FINAL_STUDY.md) |
| Chương 6 | Kết luận có điều kiện theo luồng, B, n và baseline. Tách Linux native như hướng nghiên cứu | [Kết luận nghiên cứu](RESEARCH_FINDINGS.md) |
| Phụ lục B | Ma trận logic và nguồn, mã phép đo, các bảng hai block và link scripts tái tạo | [Alias map](tables/alias_map.csv) · [Inventory](ARTIFACT_MANIFEST.csv) |

Đề xuất kiểm tra lần cuối thông số máy, chính tả tên kernel và các câu “thắng” theo điều kiện IQR/Gap/CV. Xác minh link hình, đơn vị ms/µs, GB/s, p thực và scope scratch. Kiểm tra mọi số trích dùng cùng Run ID. Chỉ cập nhật hoặc biên dịch lại báo cáo khi có yêu cầu riêng.
""")
    out("README",f"""
# Bộ phân tích V3

**Điểm bắt đầu** [Tóm tắt](EXECUTIVE_SUMMARY.md) · [Báo cáo đầy đủ](FULL_ANALYSIS_REPORT.md) · [Kiểm toán](DATA_INTEGRITY_AUDIT.md).

- [TN01–TN10](PER_EXPERIMENT_ANALYSIS.md) · [So sánh thuật toán](ALGORITHM_COMPARISON.md) · [Tối ưu](OPTIMIZATION_ANALYSIS.md).
- [Độ bất định](STABILITY_ANALYSIS.md) · [Kết luận](RESEARCH_FINDINGS.md) · [TN06](TN06_FINAL_STUDY.md).
- [Threats to validity](THREATS_TO_VALIDITY.md) · [Kế hoạch cập nhật báo cáo](REPORT_UPDATE_PLAN.md).
- [Danh mục SHA-256 và script sinh từng artifact](ARTIFACT_MANIFEST.csv).

Nguồn chính `{RID}`. Các cột `measure_id`, `block_id` và `attempt_id` dẫn tới `../runs/{RID}/attempts/<measure_id>/<block_id>/<attempt_id>/stdout.txt` hoặc `summary/raw.csv`. Mốc so sánh còn có `baseline_measure_id` và hai attempt baseline. Một dòng alias dẫn đến cùng nguồn. [Bảng logic và baseline](tables/matched_ratios.csv).

Cách chạy lại từ WSL, trong thư mục này. Python 3.12+ và các thư viện NumPy, pandas, Matplotlib cho hình, cùng Poppler để đọc metadata PDF hiện tại. Pipeline chỉ đọc snapshot, raw, source, log và checksum.

```bash
python3 -B scripts/build.py
```

CSV dùng dấu phẩy, UTF-8, số theo hệ SI. `S1/S2/Sp` là hai tỷ lệ block và tỷ lệ pooled, đơn vị ×. `E1/E2/Ep` là tỷ phần. `bind`, `n`, `p` và `B` là các tọa độ thực nghiệm. IQR trong hình là phân bố rep, còn dải giữa hai tỷ lệ block là độ nhạy, không là CI. Bảng và hình TN06 có phạm vi riêng. Kết quả cá thể có Gap/CV cao vẫn được giữ. [Phương pháp](FULL_ANALYSIS_REPORT.md) · [Độ bất định](STABILITY_ANALYSIS.md).

Tài liệu Markdown và hình khoa học được sinh từ bảng bằng script. Bản báo cáo LaTeX/PDF và tất cả run gốc là đầu vào chỉ đọc.
""")


if __name__=="__main__":
    per_experiment()
    algorithm()
    optimization()
    stability()
    tn06()
    audit_report()
    main_report()
    static_reports()
