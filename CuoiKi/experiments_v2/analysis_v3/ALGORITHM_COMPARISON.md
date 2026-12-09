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

Work O(Kp²) của Blocked-opt là công việc tổng trong vòng offset riêng. Mỗi trong p worker đọc p tổng mỗi tile. K còn điều khiển số lần barrier. Hai tile liên tiếp dùng hai buffer để worker nhanh có thể tiến trước trong khi worker khác còn đọc tile hiện tại. Barrier của tile kế tiếp tạo điều kiện an toàn khi dùng lại buffer cũ. Lợi ích cache và false sharing là suy luận từ đường truy cập và bố trí scratch. [Source scan](../runs/20261209T021743Z-v3-combined-c26893a2/source/src/scan.c) · [Source compaction](../runs/20261209T021743Z-v3-combined-c26893a2/source/src/compact.c) · [Blelloch](https://www.cs.cmu.edu/~scandal/papers/CMU-CS-90-190.html).

## Speedup, efficiency và chi phí phân bổ

| So sánh | Cặp | Median S pooled | S>1 hai block | S<1 hai block | Nhanh chắc | Chậm chắc | Đổi dấu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TN03 vs Seq, p>1 | 200 | 0.134 | 14 | 175 | 7 | 87 | 11 |
| TN03 self, p>1 | 200 | 0.987 | 95 | 94 | 71 | 32 | 11 |
| TN10 vs Seq, p>1 | 180 | 0.909 | 64 | 93 | 38 | 48 | 23 |
| TN10 self, p>1 | 180 | 1.947 | 165 | 6 | 127 | 2 | 9 |

Speedup S là tỷ lệ dương giữa hai thời gian. S<1 biểu thị chạy chậm hơn baseline. TN03 có 100/200 self pooled dưới 1 và 180/200 pooled dưới 1 so Seq. E=S/p. Với self, chi phí phân bổ (pT_p-T_self,1) có đơn vị team-giây. Nó tính cả thời gian chờ theo sức chứa của team và không đo tổng CPU time. Phạm vi pooled của (pT_p-T_self,1) ở TN03 là 0.000107–17.127 team-giây. Chênh chi phí còn gồm công việc khác đi, wait, xung, cache và layout.

Không thấy self TN03 vượt p trong các block p>1. TN10 có một hiện tượng cục bộ: par3, n=2^20, p=2, S1=1.539× và S2=2.032× (pooled 1.797×), `V3-TN10-6dd7534a7dd429e5b821`, retention 75%, block 2 vượt p còn pooled dưới p. Có thể liên quan cache, nhiễu hoặc hiệu ứng vị trí, chưa đủ lặp lại để khẳng định superlinear. So Fused/Par3 là tỷ lệ giữa hai thuật toán cùng p và không dùng để gọi superlinear. [Tỷ lệ và chi phí từng block](tables/matched_ratios.csv).

## Điểm gần bão hòa ở n=2²⁶

| Kernel | p argmin B1 | p argmin B2 | p nhỏ nhất trong 5% ở cả hai | s fit B1 | s fit B2 | RMSE B1 | RMSE B2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| blelloch | 10 | 6 | 4 | 0.666 | 0.706 | 0.046 | 0.047 |
| blocked | 6 | 14 | 10 | 0.550 | 0.548 | 0.050 | 0.016 |
| blocked_opt | 10 | 12 | 12 | 0.735 | 0.836 | 0.036 | 0.051 |
| hillis_steele | 4 | 6 | 4 | 0.643 | 0.650 | 0.052 | 0.070 |
| omp_scan | 12 | 8 | 8 | 0.327 | 0.238 | 0.034 | 0.045 |

Ngưỡng 5% chỉ mô tả p sớm nhất gần hai cực tiểu quan sát, không là kiểm định bão hòa phần cứng. Ví dụ Blocked đổi argmin giữa hai block, trong khi Blelloch gần cực tiểu từ p=4. Để phân biệt “p cao hơn không giúp nhiều” với khả năng đảo thứ hạng, xem speedup gia tăng từng bước và quy tắc hai block. 

Fit Amdahl thực hiện theo (T_p/T_1=s+(1-s)/p), bình phương tối thiểu trên p đã thử, s giới hạn [0,1]. RMSE là sai số trên T_p/T_1. Đồng thời xuất (e_p=(1/S_p-1/p)/(1-1/p)) theo p, một hệ số tuần tự hiệu dụng. Không gán s hay e_p cho lượng code tuần tự đo được. Mô hình giả thiết chi phí và tốc độ worker đơn giản hơn OpenMP/WSL. Heterogeneous CPU, PASSIVE, tile và băng thông đều có thể làm đường đo lệch lý tưởng. [Fit và điểm gần cực tiểu](tables/amdahl_and_saturation.csv) · [Giao hai block](tables/scaling_plateau.csv) · [p liền kề](tables/scaling_increments.csv) · [Amdahl](https://doi.org/10.1145/1465482.1465560).

## So sánh công bằng

TN02/TN03 xếp các kernel song song cùng n,p, B mặc định. TN10 ghép Par3/Fused cùng retention. Hướng giữa hai block cần đi cùng điều kiện Gap/CV, IQR và khoảng giao median trước khi đưa ra khuyến nghị. Nhóm kích thước lớn có thể hợp với Blocked hoặc Blocked-opt tùy n,p, còn Seq thường phù hợp workload nhỏ dưới PASSIVE. Cột `robust_leader` chỉ xuất tên nếu một kernel thắng chắc tất cả thành viên trong nhóm đã so. [Thứ hạng](tables/ranking_groups.csv) · [Độ nhạy thứ hạng](tables/ranking_sensitivity.csv).

## TN10 · Công việc và truy cập dữ liệu trong Par3 và Fused

Par3 tạo `flag[n]`, chạy inclusive scan Blocked-opt lên `flag` để tạo `pos[n]`, rồi dùng cả hai để scatter qua ba vùng parallel. Hai mảng int64 phụ chiếm 16n byte. Fused dùng một vùng parallel và hai buffer đã padding cho số đếm từng thread. Mỗi tile đồng bộ sau đếm, đọc số đếm để tính offset cục bộ, rồi đánh giá lại predicate khi ghi. Fused bỏ hai mảng phụ cùng lượt ghi/đọc trung gian của chúng. `single` ghi `kept` ở cuối vùng, tách khỏi barrier theo tile. [Compaction source](../runs/20261209T021743Z-v3-combined-c26893a2/source/src/compact.c) · [Blocked-opt source](../runs/20261209T021743Z-v3-combined-c26893a2/source/src/scan.c).

Với k phần tử giữ lại, một mô hình đếm truy cập **theo source** cho Par3 xấp xỉ 8(6n+3k) byte. Các hạng là 2n cho tạo flag, 3n cho hai lượt đọc flag và một lượt ghi pos trong scan, n+3k cho scatter. Fused có 8(2n+k) byte nếu tái sử dụng giá trị đầu vào ở lượt ghi, hoặc 8(2n+2k) nếu đếm thêm biểu thức `in[i]` ở mỗi lệnh ghi. Mô hình bỏ qua metadata, truy cập số đếm và truy cập đơn lẻ như `pos[n−1]`. Cache, write-allocate và codegen có thể làm mô hình logic khác lượng DRAM thực tế. [Timing theo retention](tables/tn10_absolute_vs_seq.csv).

## TN02–TN04 · Hai baseline, miền thắng và bão hòa

`S_self=T_alg(n,1)/T_alg(n,p)` đo khả năng mở rộng của cùng implementation. `S_Seq=T_Seq(n)/T_alg(n,p)` trả lời có vượt Seq hay không. Cả hai dùng `E=S/p` và phải đọc cùng nhãn baseline. Thời gian omp scan bao gồm scratch runtime của GCC theo scope đã niêm phong. Tỷ lệ dưới 1 là chạy chậm hơn baseline. Speedup là tỷ số dương. [Efficiency mọi n và p](tables/tn02_tn03_efficiency.csv) · [Scope và baseline](DATA_INTEGRITY_AUDIT.md).

Ở TN02, chỉ các dòng sau có ít nhất một n nhanh chắc so Seq. Dãy số mũ liên tiếp chỉ nói về các điểm đã đo. Khoảng đứt quãng không cho phép nội suy ngưỡng thắng. [Đủ hàng có và không có thắng chắc](tables/tn02_strict_win_regions.csv).

| Thuật toán | p | Số n nhanh chắc / đã đo | Số mũ log₂(n) xác nhận |
| --- | --- | --- | --- |
| blocked | 12 | 3/12 | 24, 25, 26 |
| blocked | 16 | 4/12 | 24, 25, 26, 27 |
| blocked | 4 | 3/12 | 24, 25, 27 |
| blocked | 8 | 3/12 | 22, 25, 27 |
| blocked_opt | 12 | 1/12 | 23 |
| blocked_opt | 16 | 2/12 | 22, 25 |
| blocked_opt | 4 | 1/12 | 25 |
| blocked_opt | 8 | 1/12 | 27 |

Ở TN03, n=2^26 minh họa p=16 có thể nằm sau vùng gần cực tiểu. Cột cuối lấy p nhỏ nhất có median trong 5% so với cực tiểu **riêng của mỗi block**, trên các p đã chạy. Bước lên p=16 báo `ΔT=T(p_mới)/T(p_trước)−1`. Giá trị dương là tăng thời gian. [Điểm gần cực tiểu](tables/scaling_plateau.csv) · [Mọi bước p](tables/tn03_thread_penalties.csv).

| Thuật toán | E self B1/B2 | E vs Seq B1/B2 | p nhỏ nhất gần min cả hai block |
| --- | --- | --- | --- |
| blelloch | 8.26% / 7.91% | 0.83% / 0.81% | 4 |
| blocked | 10.45% / 10.23% | 7.38% / 6.73% | 10 |
| blocked_opt | 7.72% / 7.09% | 6.18% / 6.05% | 12 |
| hillis_steele | 8.33% / 9.06% | 0.30% / 0.32% | 4 |
| omp_scan | 15.93% / 18.79% | 4.10% / 4.00% | 8 |

| Thuật toán | Bước p | ΔT B1 | ΔT B2 |
| --- | --- | --- | --- |
| blelloch | 14 → 16 | 6.52% | 3.49% |
| blocked | 14 → 16 | -1.56% | 7.24% |
| blocked_opt | 14 → 16 | 10.07% | 7.09% |
| hillis_steele | 14 → 16 | 6.33% | -3.58% |
| omp_scan | 14 → 16 | -7.55% | 4.04% |

Block 1 và 2 cùng ghi nhận Blocked-opt chậm thêm khi tăng 14→16 ở n=2^26 (+10,07%, +7,09%). Blocked và omp scan đổi hướng giữa hai block ở cùng bước. Điểm gần min và dấu của bước tăng p do đó trả lời hai câu hỏi khác nhau. [Đầy đủ bước p](tables/tn03_thread_penalties.csv).

![Efficiency TN03 theo n, p và baseline](figures/TN03_efficiency.png)

Work/span giải thích vì sao thêm p chỉ giảm phần work chia được tới khi chiều sâu phụ thuộc và đồng bộ chi phối. Seq có work tuyến tính và tránh team startup. Hillis–Steele làm O(n log n) work. Blelloch có work O(n) với các mức lên/xuống cây có barrier. Blocked dùng phân đoạn liên tiếp và Blocked-opt gắn số lần đồng bộ, đọc partial sums với số tile. Trần Amdahl là mô hình của phần tuần tự cố định. Phần tuần tự suy ra từ tỷ lệ thực nghiệm trộn cả overhead, thời gian chờ và truy cập bộ nhớ. V3 thiếu số đo tách các chi phí này. [Nguồn scan](../runs/20261209T021743Z-v3-combined-c26893a2/source/src/scan.c) · [Chẩn đoán Amdahl](tables/amdahl_and_saturation.csv).

TN04 giữ lượng việc mỗi thread L. Weak efficiency là `T(L,1)/T(pL,p)`, còn aggregate throughput so một thread là `(pL/T(pL,p))/(L/T(L,1))=p×weak efficiency`. Mốc lý tưởng là p× khi thời gian không đổi. Dưới đây là L=2^20, p=16. Hình bao quát cả hai L và mọi p đã định nghĩa. [Bảng weak scaling](tables/weak_scaling.csv) · [PDF weak scaling](figures/TN04_weak.pdf).

| Thuật toán | Weak efficiency B1/B2 | Aggregate throughput scaling B1/B2 × |
| --- | --- | --- |
| blelloch | 5.20% / 4.70% | 0.832 / 0.751 |
| blocked | 6.47% / 5.50% | 1.035 / 0.881 |
| blocked_opt | 6.03% / 4.08% | 0.965 / 0.653 |
| copy | 4.20% / 6.99% | 0.672 / 1.118 |
| hillis_steele | 3.91% / 4.93% | 0.626 / 0.789 |
| omp_scan | 9.71% / 8.61% | 1.553 / 1.377 |

Ở lát này, Copy qua mốc throughput 1× ở block 2 nhưng dưới mốc ở block 1. Omp scan vượt 1× trong cả hai block song còn xa đường lý tưởng 16×. Hai kết quả cần đọc với baseline một thread cùng kernel và lượng việc/thread. [Bảng weak scaling](tables/weak_scaling.csv).
