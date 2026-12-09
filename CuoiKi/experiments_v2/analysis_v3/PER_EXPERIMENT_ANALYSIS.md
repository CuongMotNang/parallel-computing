# Phân tích TN01–TN10 theo giao thức V3

Các giả thuyết dưới đây là kỳ vọng cơ chế dùng để diễn giải dữ liệu đã thu. Cùng điều kiện nền cho các TN timing là int64, seed 2026, cùng binary GCC 15.2, PASSIVE/spread/threads, 2 block xáo trộn, mỗi block 10 rep và hai warm-up. TN09 chủ động đổi bind và TN06 dùng Run ID chẩn đoán riêng. Thời gian kernel là biến đáp ứng cơ sở. Các thống kê, cỡ mẫu và đường dẫn về attempt nằm trong [bảng timing theo yêu cầu logic](tables/logical_timings.csv), [bảng ghép baseline](tables/matched_ratios.csv) và [coverage](tables/coverage_by_TN.csv). Các từ “nhanh chắc” và “chậm chắc” dùng quy tắc bảo thủ hai block mô tả trong [báo cáo phương pháp](FULL_ANALYSIS_REPORT.md).

## TN01 · Correctness

**Câu hỏi.** Các hiện thực có cho đúng tổng tiền tố bao hàm và compaction ổn định thứ tự trong miền benchmark không? Kỳ vọng là đầu ra từng phần tử trùng tích lũy tuần tự, kể cả biên n, đội luồng, input và tỷ lệ giữ. Biến độc lập là thuật toán, n, p, B, seed/retention theo suite. Biến phụ thuộc là kết quả chính xác, count, canary và team, không dùng thời lượng suite để xếp hạng.

**Kết quả.** Gốc 945/945 ca, mở rộng 51.940/51.940 ca. Mọi process timing có kết quả team/check qua guard. Driver xác thực toàn bộ đầu ra ở warm-up đầu và rep cuối, count compaction mỗi rep. Prefix có cộng số nguyên nên so giá trị trực tiếp. Các chiều nguồn hỗ trợ trường hợp cận biên trong suite, không chứng minh đúng với tràn int64, truyền mảng chồng nhau, gọi đồng thời các kernel có scratch tĩnh hoặc p ngoài giới hạn. [Bằng chứng TN01](tables/audit.json) · [Source driver](../runs/20261209T021743Z-v3-combined-c26893a2/source/experiments_v2/src/bench.c) · [Suite mở rộng](../runs/20261209T021743Z-v3-combined-c26893a2/source/experiments_v2/tests/correctness.c).

## TN02 · Size scaling

**Câu hỏi.** Khi tăng n, chi phí cố định được khấu hao đến đâu và khi nào kernel song song vượt Seq? Kỳ vọng ở n nhỏ là team/barrier chiếm phần lớn thời gian, ở n lớn chi phí truy cập và phụ thuộc scan tăng vai trò. Biến độc lập là n từ 2¹⁶ đến 2²⁷, thuật toán và p=1,2,4,8,12,16 cho các kernel song song. B mặc định. So thời gian với Seq cùng n và với phiên bản p=1 của cùng kernel. Copy là tham chiếu truy cập, không dùng như thuật toán prefix.

**Kết quả.** 259/300 cặp p>1 có pooled speedup dưới 1 so Seq và 18 cặp vượt Seq theo quy tắc hai block. Ví dụ mạnh nhất trong tập đạt quy tắc là blocked, n=2^25, p=12, S1=1.318× và S2=1.391× (pooled 1.376×), `V3-TN02-53d3298d5e4c4294356a`. Đây là một tọa độ, không là mốc hòa vốn cố định. Dãy `confirmed_n` ghi các n thắng chắc, có thể gián đoạn. Hệ số chi phí O(n log n) của Hillis–Steele vẫn xuất hiện trên các n lớn. Với Blelloch, work tuyến tính không loại được nhiều mức đồng bộ. [Điểm thắng theo n](tables/size_crossover.csv) · [Speedup đầy đủ](tables/matched_ratios.csv).

![Median hai block và IQR theo kích thước](figures/TN02_size.png)

## TN03 · Strong scaling

**Câu hỏi.** Ở n cố định, p tăng có rút latency, giúp vượt Seq hay chỉ rút thời gian so p=1 cùng thuật toán? Kỳ vọng lợi ích bão hòa khi đồng bộ, giới hạn băng thông và đường phụ thuộc phối hợp. Lưới n là 2¹⁶, 2¹⁸, 2²⁰, 2²³, 2²⁶ và p=1,2,4,6,8,10,12,14,16. Biến phụ thuộc là wall-time, S, E, throughput và chi phí phân bổ theo team. Giữ hai baseline riêng.

**Kết quả.** So Seq ở p>1 có 180/200 pooled dưới 1. So self p=1 ở p>1 có 100/200 pooled dưới 1. Điểm self cao nhất là omp_scan, n=2^23, p=4, S1=2.860× và S2=3.362× (pooled 3.162×), `V3-TN02-8e30c5811b0159efa91f`. Với omp scan, so Seq bao gồm chi phí buffer mà compiler để trong timer của omp scan. Hệ số Amdahl từ wall-time là chẩn đoán của toàn cơ chế, chưa phải đo tỷ lệ code tuần tự. Kiểm tra các bước p, kể cả 12→14 và 14→16, trong [tỷ lệ p liên tiếp](tables/scaling_increments.csv). [Mô hình và bão hòa](tables/amdahl_and_saturation.csv).

![Hai loại speedup theo p và n](figures/TN03_strong.png)

## TN04 · Weak scaling

**Câu hỏi.** Giữ lượng việc mỗi luồng w=n/p cố định có giữ wall-time gần T(w,1) không? Tăng p đi cùng n tăng, nên dung lượng tổng, cache dùng chung và số người tham gia barrier cũng đổi. So w=2¹⁶, 2²⁰, p=1,2,4,8,16 trên 5 scan song song và Copy. Mốc là cùng thuật toán ở n=w, p=1. Throughput lý tưởng tăng p lần, hiệu suất weak là T(w,1)/T(pw,p).

**Kết quả.** Cả 48 điểm p>1 có tỷ lệ pooled dưới 1. Median qua lưới hiện tại là 0.099×. Điểm cao nhất vẫn chỉ omp_scan, n=2^21, p=2, S1=0.689× và S2=0.648× (pooled 0.658×), `V3-TN02-c9258a1ac3c7ef054f41`. Điều này mô tả weak scaling theo latency. Throughput tổng có thể vẫn tăng vì mức việc lớn hơn, đọc cột `aggregate_scaling`. Toàn bộ TN04 dùng lại nguồn TN02, không tạo process độc lập mới. Hillis–Steele/Blelloch còn đổi số mức theo n, trong khi Copy phản ánh tài nguyên bộ nhớ chia sẻ. [Thống kê yếu và nguồn](tables/weak_scaling.csv).

![Hai mức workload trên mỗi luồng](figures/TN04_weak.png)

## TN05 · Ablation và phiên bản

**Câu hỏi.** Tiling, padding, pragma SIMD, offset riêng và double buffer có thay đổi latency trong cùng nhóm tọa độ không? Kỳ vọng giảm đồng bộ hoặc tăng locality cho trường hợp phù hợp. So chuỗi V0→V5, năm biến thể bỏ tối ưu với V5, và V5 với Blocked-opt gốc. n∈{2²⁰,2²³,2²⁶}, p∈{4,8,16}. Biến phụ thuộc là tỷ lệ median theo block và khả năng giữ hướng hiệu ứng. V0 thực thi Blocked và no_double_buffer dùng V4.

**Kết quả.** V5 nhanh chắc hơn no_private_offsets tại 6/9 và no_double_buffer tại 3/9. V3/V2 có 7/9 đổi hướng. Assembly có `vpaddq` YMM ở cả V5 và no_simd_pragma, nên hiệu ứng so sánh là thay đổi pragma trong build này. Cơ chế offset riêng/double buffer còn đổi đường đồng bộ. Tiling có thể tăng số barrier và chi phí carry nếu tile nhỏ. [Phân tích tối ưu](OPTIMIZATION_ANALYSIS.md) · [Assembly](tables/assembly_checks.csv).

![Tỷ lệ V5 với đối chứng theo tọa độ](figures/TN05_ablation.png)

## TN06 · Thời gian pha

**Câu hỏi.** Có thể đo thời gian theo pha V5 mà vẫn giới hạn được can thiệp ở mức đã duyệt không? Biến độc lập theo từng giai đoạn là instrumentation, thứ tự, phiên, timer, cách ghép cặp và số lần gọi trong batch. Đáp ứng là wall-time, H, CV, Gap, độ phân giải các khoảng theo thread và P90 A/A. Hồ sơ gốc kiểm tra n=2²⁰, p=4/16 theo A–B/B–A. Redesign thêm p, n, chế độ đo và đối chứng sham trong phạm vi của pilot. Noise Study giữ V5 ở cả hai nhãn.

**Kết quả.** Original/calibration và confirmation chưa đủ điều kiện, review01 NO-GO 4/4 tọa độ, noise01 dừng sớm 1/6 phiên. Thiết kế batch không đưa P90 dưới 5% trong phiên A/A quan sát được. 15 cấu hình timing TN06 chính thức chưa thu. Các khoảng đo chỉ là chẩn đoán, không thể suy ra tỷ trọng pha của V5. [Báo cáo riêng TN06](TN06_FINAL_STUDY.md).

## TN07 · Block size

**Câu hỏi.** B nào giảm thời gian do locality và đồng bộ cùng lúc? So Blocked-opt tại n=2²⁰,2²³,2²⁶, p=2,4,8,12,16, B=2⁹…2²⁰. Mốc là B=2¹⁵ cùng tọa độ và block. Giá trị tối ưu mô tả là argmin theo block. Tập ứng viên hữu ích loại chỉ B bị một B khác thắng chắc.

**Kết quả.** Ở lưới ngoài B mặc định, 17/165 nhanh chắc hơn mặc định, 40/165 chậm chắc. B nhỏ tăng số tile ceil(n/(Bp)) và số lần barrier, B lớn có thể giảm locality hoặc làm nhiều thread trống ở tile cuối. Hai block cho vài mức B tốt nhất khác nhau, nên kết luận dùng tập không bị trội theo quy tắc thay cho một B duy nhất. [Tập B và điểm tốt nhất](tables/block_choice.csv).

![Medians/IQR của Blocked-opt theo B](figures/TN07_block_size.png)

## TN08 · Băng thông hiệu dụng

**Câu hỏi.** Scan tiến gần Copy đến mức nào trong cùng n, p, bind và block? Biến độc lập là n=2¹⁶,2²⁰,2²³,2²⁶,2²⁷, p trong lưới nền, Copy, Blocked, Blocked-opt và Seq. Seq chỉ p=1. Báo 16n/T theo GB/s thập phân và Tcopy/Tkernel. Mô hình Blocked và Blocked-opt dùng tối thiểu 24n byte truy cập logic bậc chính từ hai lượt đọc và một lượt ghi. Cache có thể phục vụ lượt đọc lại.

Các cực đại pooled riêng ở n=2²⁶ trong lưới đã đo có thể ở p khác nhau. Cột Copy fraction dùng đúng cùng p.

| Kernel | p tại max | 16n/T (GB/s) | Tcopy/Tkernel | Nguồn |
| --- | --- | --- | --- | --- |
| seq | 1 | 18.238 | 0.937 | V3-TN02-c1f8f40c42f8692276b6 |
| copy | 4 | 35.136 | 1.000 | V3-TN02-acfa71e5889798e5a7cf |
| blocked | 12 | 21.310 | 0.764 | V3-TN02-4a3c1ce14e4daae3071c |
| blocked_opt | 12 | 20.724 | 0.743 | V3-TN02-7b02a63e229712ddbf6e |

Copy dùng vòng truy cập liên tiếp có SIMD và không tính tổng tiền tố. Vì vậy throughput hiệu dụng của Copy là mốc đo của kernel này. Thiếu bộ đếm DRAM nên không xác nhận băng thông vật lý hoặc số byte đọc từ RAM. TN08 tái sử dụng toàn bộ nguồn từ TN02. [Bảng băng thông hai block và mô hình byte](tables/bandwidth.csv).

![Băng thông hiệu dụng của Copy, Blocked và Blocked-opt](figures/TN08_copy.png)

## TN09 · Binding và affinity guest

**Câu hỏi.** Đổi false/close/spread dưới wait PASSIVE có giảm thời gian một cách nhất quán không? Hai kernel Blocked/Blocked-opt, n=2²⁰ và 2²⁶, sáu mức p. So chính với false và so phụ spread/close cùng block. Mỗi policy đo độc lập và driver lưu TEAM/affinity guest ở warm-up đầu. Kỳ vọng balance hoặc locality thay đổi tùy cách hệ thống ảo ánh xạ CPU.

**Kết quả.** 5/48 so sánh close/spread với false nhanh chắc, 23/48 đổi hướng qua block. Ngay cả cùng bind spread, nguồn TN09 được đo riêng vì có probe. Dữ liệu ghi mask vCPU nhưng không cho phép tách P/E core hay gán khác biệt cho migration host. [Tỷ lệ theo policy](tables/matched_ratios.csv) · [Audit attempts và stdout affinity](../runs/20261209T021743Z-v3-combined-c26893a2/attempts).

![Bind ở workload lớn so với false](figures/TN09_affinity.png)

## TN10 · Stream compaction

**Câu hỏi.** Fused giảm chi phí tạo mảng cờ/vị trí của Par3, và khi nào cả hai vượt Seq? n=2²⁰,2²³,2²⁶, p=1,2,4,8,12,16 cho Par3/Fused, retention 0/10/25/50/75/100%. Dùng input/predicate xác định target count, Seq cùng n và retention, Par3 cùng p, cùng block. Đo thời gian, throughput đầu vào và count đầu ra. Seq quét có nhánh predicate, Par3 tạo flags và positions rồi scatter, Fused đếm và phân phối offset theo tile, giảm hai mảng phụ lớn. Retention thay đổi số ghi và hành vi nhánh, nên không giả định tỷ lệ tốc độ đơn điệu.

**Kết quả.** Fused nhanh hơn Par3 ở cả hai block tại 108/108 tọa độ, 76/108 đạt quy tắc chắc. So Seq ở p>1 vẫn có 110/180 pooled dưới 1 khi gộp hai thuật toán song song. Điểm vượt Seq lớn nhất ở tập này là fused, n=2^26, p=16, S1=3.273× và S2=3.387× (pooled 3.315×), `V3-TN10-db137066c311d5fb6291`, retention 50%. Mức tăng tốc phụ thuộc n, p và tỷ lệ giữ. Count ở biên 0 và 100% nằm trong guard, nên không xem các điểm biên là lỗi dữ liệu chỉ vì tốc độ khác xu hướng. [Tỷ lệ theo retention](tables/compaction_retention.csv) · [Timing và count](tables/logical_timings.csv).

![Compaction so với Seq qua 6 tỷ lệ giữ](figures/TN10_compaction.png)

## TN10 · Mức cải thiện và thời gian tuyệt đối theo retention

Đơn vị so sánh là một tọa độ (n, p, retention), khớp baseline theo measurement block. Mỗi tọa độ cho một tỷ lệ pooled, tính từ hai median của 20 rep cho từng kernel. Hai median block cùng có lợi cho Fused ở 108/108 tọa độ. 76 tọa độ qua kiểm tra chất lượng, tách median chéo block và tách IQR trong từng block. Mức thấp nhất tại n=2^26, p=2, giữ 50% và mức cao nhất tại n=2^20, p=1, giữ 0%. IQR trong bảng là Q3−Q1 **giữa các tỷ lệ theo tọa độ**. IQR trên đường thời gian dùng các rep của từng measurement block. [108 cặp và attempt](tables/tn10_fused_par3_grid.csv) · [Nhóm một và hai chiều](tables/tn10_fused_par3_groups.csv).

| Nhóm | N | Min × | Q1 × | Median × | Q3 × | IQR × | Max × | Nhanh chắc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Toàn lưới | 108 | 1.198 | 1.557 | 1.999 | 2.478 | 0.922 | 3.321 | 76 |
| n=2^20 | 36 | 1.230 | 1.509 | 1.867 | 2.235 | 0.726 | 3.321 | 25 |
| n=2^23 | 36 | 1.206 | 1.676 | 2.165 | 2.518 | 0.842 | 3.193 | 21 |
| n=2^26 | 36 | 1.198 | 1.576 | 2.143 | 2.612 | 1.036 | 3.189 | 30 |
| p=1 | 18 | 1.237 | 1.373 | 1.565 | 2.358 | 0.985 | 3.321 | 16 |
| p=2 | 18 | 1.198 | 1.358 | 1.576 | 2.382 | 1.023 | 2.756 | 14 |
| p=4 | 18 | 1.293 | 1.535 | 1.713 | 2.103 | 0.568 | 3.193 | 6 |
| p=8 | 18 | 1.391 | 1.658 | 1.989 | 2.313 | 0.655 | 2.527 | 13 |
| p=12 | 18 | 1.725 | 1.976 | 2.399 | 2.584 | 0.608 | 3.084 | 14 |
| p=16 | 18 | 1.773 | 2.146 | 2.443 | 2.774 | 0.628 | 3.158 | 13 |
| Giữ 0% | 18 | 1.359 | 2.050 | 2.427 | 2.808 | 0.758 | 3.321 | 13 |
| Giữ 10% | 18 | 1.622 | 1.728 | 2.151 | 2.476 | 0.748 | 3.158 | 14 |
| Giữ 25% | 18 | 1.341 | 1.447 | 1.645 | 1.968 | 0.521 | 2.760 | 12 |
| Giữ 50% | 18 | 1.198 | 1.240 | 1.446 | 1.878 | 0.638 | 2.109 | 13 |
| Giữ 75% | 18 | 1.354 | 1.424 | 1.667 | 2.052 | 0.628 | 2.766 | 12 |
| Giữ 100% | 18 | 2.039 | 2.294 | 2.500 | 2.737 | 0.443 | 3.084 | 12 |

Ở mức gộp theo retention, median lợi thế thấp nhất tại 50% (1,446×) và cao nhất tại 100% (2,500×). Nhóm 100% cũng có IQR nhỏ nhất theo retention (0,443×). Theo p, median tăng từ 1,565× ở p=1 lên 2,443× ở p=16, song p=4 chỉ có 6/18 thắng chắc. Chênh lệch về tỷ lệ và độ chắc cần đọc riêng. Mỗi nhóm retention trộn n và p đã đo, vì vậy dùng heatmap để kiểm tra điều kiện của xu hướng. [Thống kê nhóm](tables/tn10_fused_par3_groups.csv).

![T(Par3)/T(Fused) pooled, dấu sao đánh dấu lợi thế bảo thủ](figures/TN10_fused_par3_heatmap.png)

Khi so với Seq compaction p=1 và khóa cùng n, retention, mẫu số là 108 tọa độ cho **mỗi** thuật toán, gồm cả p=1 của kernel song song. [Từng đối chiếu cùng baseline Seq](tables/tn10_absolute_vs_seq.csv).

| Target | N | Median pooled × | Nhanh cả hai | Nhanh chắc | Chậm chắc | Đổi hướng |
| --- | --- | --- | --- | --- | --- | --- |
| fused | 108 | 0.964 | 47 | 30 | 26 | 13 |
| par3 | 108 | 0.575 | 17 | 8 | 46 | 10 |

Tại n=2^26, p=16, các cặp số đọc theo thứ tự block 1 / block 2. Retention thay cả thời gian Seq ở tử số và thời gian target ở mẫu số. Độ dốc của speedup vì vậy không cho biết kernel chậm đi bao nhiêu. Số lần ghi phụ thuộc số phần tử giữ lại. Hành vi dự đoán nhánh còn phụ thuộc phân bố đầu vào, vectorization và codegen. V3 không đo branch misses. [Thời gian tuyệt đối mọi tọa độ](tables/tn10_absolute_vs_seq.csv) · [PDF với ba kích thước](figures/TN10_compaction.pdf).

| Giữ | Seq ms B1/B2 | Fused ms B1/B2 | Par3 ms B1/B2 | Fused vs Seq × | Par3 vs Seq × |
| --- | --- | --- | --- | --- | --- |
| 0% | 33.812 / 37.662 | 38.847 / 39.833 | 123.512 / 99.014 | 0.870 / 0.945 | 0.274 / 0.380 |
| 10% | 96.577 / 100.868 | 41.958 / 48.061 | 133.311 / 135.635 | 2.302 / 2.099 | 0.724 / 0.744 |
| 25% | 164.918 / 164.004 | 58.806 / 55.959 | 145.483 / 156.020 | 2.804 / 2.931 | 1.134 / 1.051 |
| 50% | 249.523 / 252.417 | 76.243 / 74.528 | 163.555 / 153.989 | 3.273 / 3.387 | 1.526 / 1.639 |
| 75% | 163.670 / 167.748 | 61.666 / 77.629 | 157.876 / 169.548 | 2.654 / 2.161 | 1.037 / 0.989 |
| 100% | 62.130 / 61.628 | 64.928 / 52.464 | 151.002 / 169.998 | 0.957 / 1.175 | 0.411 / 0.363 |

Ví dụ, từ giữ 0% sang 50%, pooled Fused tăng từ 39.614 ms lên 75.765 ms. Seq tăng từ 36.070 ms lên 251.180 ms. Fused mất thêm thời gian tuyệt đối nhưng speedup tăng từ 0.911× lên 3.315× vì Seq tăng mạnh hơn. Cần giữ cả hai đại lượng khi diễn giải hiệu ứng retention. [Medians trực tiếp và tỷ lệ](tables/tn10_absolute_vs_seq.csv).

## TN07 · Tile, đồng bộ và số luồng có việc

B là tối đa số phần tử mỗi thread trong tile. Tile danh định có pB phần tử và K=ceil(n/(pB)). Tile cuối có `r=n−(K−1)pB` phần tử, tương ứng ceil(r/B) thread có input. Đủ p thread vẫn tham gia đồng bộ. `scan_blocked_opt` có một `omp barrier` trong thân tile (K lần explicit trên team) và một hội tụ ngầm khi kết thúc parallel region. Bảng tách hai loại. Input/output logic danh định là 8pB byte mỗi phía, tile cuối thực tế là 8r byte mỗi phía. Footprint này đếm một địa chỉ một lần dù source có thể đọc lại. [Worker](../runs/20261209T021743Z-v3-combined-c26893a2/source/src/scan.c) · [180 cấu hình và baseline](tables/tn07_tile_work.csv).

| n | p | B | pB | K | Thread tile cuối | Tile I/O logic (byte) | Thời gian ms B1/B2 | × vs B mặc định B1/B2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2^20 | 16 | 524288 | 8388608 | 1 | 2 | 134217728 | 1.089 / 0.948 | 0.774 / 0.851 |
| 2^26 | 16 | 512 | 8192 | 8192 | 16 | 131072 | 1259.616 / 1527.598 | 0.047 / 0.039 |
| 2^26 | 16 | 32768 | 524288 | 128 | 16 | 8388608 | 59.727 / 59.363 | 1.000 / 1.000 |
| 2^26 | 16 | 524288 | 8388608 | 8 | 16 | 134217728 | 53.889 / 49.965 | 1.108 / 1.188 |

![Thời gian kernel và K cho p=4/16 trên ba n](figures/TN07_tile_barriers.png)

B nhỏ làm tăng số vòng đồng bộ và số lượt đọc bảng partial sums. B lớn đổi working set mỗi thread và mức đầy của tile cuối. Với n=2^20, p=16, B=524288 có K=1 nhưng chỉ hai thread có input. Cùng K vẫn có thể khác B, số luồng có việc hoặc locality. Thời gian theo K bao gồm toàn bộ thay đổi đó. Dữ liệu không tách riêng thời gian barrier hay xác nhận một B tối ưu chung. [Hiệu năng theo B và tập chưa bị trội](tables/block_choice.csv).

Baseline dùng cùng n, p, policy và B₀=32768. Có 165 đối chiếu B khác B₀ và 15 hàng tham chiếu đồng nhất. Lưới TN07 thiếu p=1 cùng B cho các B khác mặc định. 495 hàng self cũ (165 cấu hình × 3 cách tổng hợp) lệch B được đánh dấu `do_not_use` và không đi vào phân tích. [Tỷ lệ dùng chính thức](tables/tn07_tile_work.csv) · [Ngoại lệ legacy](tables/legacy_baseline_exceptions.csv).
