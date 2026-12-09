# TN06 · Nghiên cứu giới hạn đo thời gian pha

**Kết quả cuối.** Chuỗi kiểm chứng chưa chứng minh được sai lệch của phép đo pha nằm trong biên chấp nhận. Original instrumentation chưa nghiệm thu. Review01 NO-GO tại 4/4 tọa độ. Noise Study kết thúc do futility sau phiên 1/6. M3 chưa được mở kiểm chứng và 15 cấu hình TN06 chính thức không có timing. Kết luận này tách khỏi Combined và từ chối suy diễn tỷ trọng thời gian từng pha của V5.

## V5 có instrumentation và xác nhận

Mục tiêu ban đầu là phân biệt reduce, barrier, offset và scan trên từng tile. M1 dùng cùng cấu trúc V5, chèn 5 lần đọc timer/tile/thread và 2 lần mỗi thread quanh toàn vùng thân. Timer sát barrier có thể thay đổi lúc tới barrier. Cộng dồn và giữ timestamp qua lời gọi thay đổi codegen. Với n=2²⁰ và mặc định B, probe cô lập ước lượng 42 lần đọc/thread ở p=4, 12 ở p=16. Median probe trước là 24,37 ns và 28,83 ns mỗi lời gọi, tương ứng khoảng 1,024 và 0,346 µs mỗi thread, chưa tính tương tác khi gọi trong kernel. [Source worker](../runs/20261209T021743Z-v3-combined-c26893a2/source/experiments_v2/src/tiled.inc) · [Probe và assembly chẩn đoán](../tn06_reviews/20261209T031518Z/TN06_FOLLOWUP_REPORT.md).

Hai lượt hiệu chỉnh/xác nhận mỗi lượt 80 rep và 16 warm-up tại p=4/16. H là tỷ lệ median instrumented/V5 cùng block trừ 1. Điều kiện cũ kiểm tra Gap/CV cả hai biến thể, H không âm và độ lệch H ≤10 điểm phần trăm.

| Lượt | p | H B1 | H B2 | Gap V5 | Gap đo pha | CV cao nhất | Gate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Hiệu chỉnh | 4 | 18.69% | 20.62% | 7.37% | 5.65% | 27.06% | Trượt |
| Hiệu chỉnh | 16 | -15.65% | -7.01% | 13.36% | 24.97% | 18.08% | Trượt |
| Xác nhận | 4 | 38.27% | -4.86% | 1.22% | 43.59% | 69.56% | Trượt |
| Xác nhận | 16 | 7.22% | 7.41% | 8.50% | 8.69% | 13.67% | Cục bộ đạt |

Phiên xác nhận có binary giống phiên trước, nhưng p=16 đổi từ H âm sang đạt cục bộ. p=4 có một rep gần 1,96 ms trong khi phần còn lại khoảng 0,47–0,62 ms, cùng lúc tổng khoảng barrier ở các thread tăng. Chênh lệch quan sát được không xác định nguyên nhân độc nhất. Khoảng barrier bao gồm chờ đến đồng bộ và lập lịch. So hai process liền nhau không phải đo đồng thời. [Dữ liệu hiệu chỉnh](tables/tn06_calibration.csv) · [Raw phase chẩn đoán](../tn06_reviews/20261209T031518Z/phase-diagnostics.csv).

## Redesign M0–M4 và review01

M0 dùng V5, M1 giữ instrumentation cũ. M2 lấy mẫu nửa tile và đo bốn khoảng, M3 lấy cùng tập tile với ba mốc cho hai nhóm. M4 dùng đường worker M2, giữ ghi record và lời gọi gián tiếp nhưng target clock là hàm trả hằng. So M4/M0 vẫn bao gồm thay đổi codegen, nhánh, store và dao động giữa process. So M2/M4 không phân rã cộng được thành “chi phí timer thuần”.

Review01 gồm 80 process, 800 rep và 160 warm-up tại n=2²⁰,2²³ và p=4,16. Hai phiên đủ dữ liệu và verify không mở gate. Tổng hợp pre-scan của M2 cộng reduce/barrier/offset trong cùng record tile/thread, lấy mean trong rep rồi median theo block. M3 dùng trực tiếp khoảng pre-scan với cùng thứ tự tổng hợp. Không cộng ba median pha của M2. [Giao thức review01](../tn06_redesign/PROPOSED_PROTOCOL.md) · [Báo cáo chính thức review01](../tn06_redesign/evidence/pilot-review01/TN06_REVIEW01_RESULTS.md).

| Cách đo | Block | H min | H max | Block trong [0%,5%] | CV max | Gap max |
| --- | --- | --- | --- | --- | --- | --- |
| M0 | 16 | 0.00% | 0.00% | 16 | 31.21% | 46.11% |
| M1 | 16 | -25.79% | 93.87% | 2 | 30.90% | 63.04% |
| M2 | 16 | -15.93% | 26.36% | 5 | 43.59% | 79.62% |
| M3 | 16 | -29.20% | 49.37% | 5 | 26.55% | 44.38% |
| M4 | 16 | -26.55% | 86.22% | 3 | 26.20% | 46.04% |

| Cách đo | Khoảng thời gian | Qua độ phân giải | Median µs min–max | Ngưỡng µs min–max |
| --- | --- | --- | --- | --- |
| M2 | barrier | 16/16 | 35.362–289.296 | 0.480–0.720 |
| M2 | offset | 0/16 | 0.068–0.195 | 0.480–0.720 |
| M2 | reduce | 16/16 | 8.635–66.650 | 0.480–0.720 |
| M2 | scan | 16/16 | 13.196–86.967 | 0.480–0.720 |
| M3 | pre_scan | 16/16 | 43.469–346.135 | 0.480–0.720 |
| M3 | scan | 16/16 | 13.075–91.403 | 0.480–0.720 |

Offset M2 ngắn hơn ngưỡng 20× clock floor tại cả 16 block. Hai nhóm M3 qua độ phân giải 32/32 nhưng vẫn cần ổn định và mức can thiệp chấp nhận được. Kiểm tra chéo M2/M3 đạt 23/32, gồm 12/16 pre-scan, 11/16 scan. Chênh phần tỷ trọng nhỏ có thể cùng xuất hiện với chênh median lớn, vì chuẩn hóa tỷ trọng có thể che dịch chuyển đồng đều của hai nhóm. M4 dao động −26,55% đến +86,22%, nên bỏ lời gọi clock thật không đủ để khôi phục một đối chứng ổn định trong những phiên này. [Tổng hợp từng phương pháp](tables/tn06_review01_methods.csv) · [Độ phân giải](tables/tn06_review01_resolution.csv) · [So nhóm](tables/tn06_review01_groups.csv).

## A/A Noise Study

A và B cùng gọi đúng hàm V5. D0 dùng process độc lập, D1 dùng cùng process với hai nửa, D2 xen kẽ từng cặp, D3/D4 dùng batch 8/32. Batching tái sử dụng mảng và runtime, nên phải kiểm tra cả P90 lẫn thay đổi median per-call. Thiết kế dự kiến 6 phiên trên 3 ngày. Quy tắc dừng sớm cho phép loại ứng viên khi một điều kiện từng phiên đã trượt.

| Thiết kế | P90 nhỏ nhất | P90 lớn nhất | Tọa độ qua P90 5% | Max lệch per-call tuyệt đối vs D2 |
| --- | --- | --- | --- | --- |
| D0 | 14.14% | 48.77% | 0/4 | 73.34% |
| D1 | 13.79% | 68.47% | 0/4 | 22.83% |
| D2 | 9.84% | 33.15% | 0/4 | 0.00% |
| D3 | 6.98% | 37.32% | 0/4 | 21.41% |
| D4 | 6.83% | 22.33% | 0/4 | 26.57% |

Phiên 1 có 224 process, 480 cặp, 960 cửa sổ. D2/D3/D4 trượt P90 ở cả bốn tọa độ, nên trạng thái `EARLY_STOP_FUTILITY` có 1/6 phiên, không có CI tạm hoặc kết quả 6 phiên. D3/D4 còn có điểm per-call đổi quá ngưỡng 10%, phù hợp với việc batching có thể đổi workload quan sát. Các con số P90 được tính lại từ 24 cặp mỗi tọa độ/thiết kế và khớp JSON quyết định. CSV checkpoint lịch sử dùng lại tên `p90_abs` cho cờ nên bảng phân tích lấy JSON và tái tính từ paired ratios. [Quyết định gốc](../tn06_noise_study/evidence/aa-noise01/AA_DECISION.json) · [P90 đã tái tính](tables/tn06_noise01.csv).

![P90 của A/A theo thiết kế và tọa độ trong phiên 1](figures/TN06_noise.png)

## Kết luận được phép và hướng Linux native

**Đã kiểm tra được.** Chi phí đọc timer có quy mô hữu hạn qua probe. Thay cách đo có thể giữ đủ độ phân giải cho pre-scan và scan. Dữ liệu tại phiên A/A đã chạy phủ định khả năng đáp ứng quy tắc 5% của cả ba ứng viên theo giao thức này. Dừng sớm là quyết định hợp lệ ngay khi điều kiện bắt buộc đã trượt.

**Chưa định lượng được.** Tỷ trọng reduce/barrier/offset/scan của V5 nguyên gốc, phí do timer thuần, chi phí scheduler, codegen và cache tách rời. A/A giữa các nhãn không có instrumentation chỉ kiểm tra độ nhiễu của cách đo đã chọn. Nó không ước lượng riêng hiệu ứng của M3. Kết quả không xác định WSL2 là nguyên nhân duy nhất.

**Nghiên cứu tiếp.** Linux native cần giao thức và Run ID riêng, kiểm tra cùng compiler/source, policy, topology, AC, bộ đếm khả dụng rồi làm A/A trước. Vượt A/A mới đánh giá M3 với đối chứng cùng coarse worker và biên can thiệp đã khóa. So giữa môi trường cần phép đối chứng có kiểm soát; không gộp tỷ lệ với Combined. [Đề xuất native và M3](../tn06_noise_study/M3_MEASUREMENT_PROPOSAL.md).
