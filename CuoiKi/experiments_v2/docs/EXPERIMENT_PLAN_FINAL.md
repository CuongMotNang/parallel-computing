# Kịch bản thực nghiệm đã khóa

Ghi chú vận hành hiện hành: runner `locked` đã triển khai đọc CSV; lệnh `run full` vẫn thuộc lưới cũ. Chiến dịch khóa cần `--gate-run` hợp lệ. Xem [quyết định mới nhất](GO_NO_GO_DECISION.md).

Ma trận khóa là [FINAL_EXPERIMENT_MATRIX.csv](FINAL_EXPERIMENT_MATRIX.csv), SHA-256 `f4d77efb39169343650009779fbed909cbf4ea07e63e2d5036f93523c65358c5`. File ghi cả 1.438 yêu cầu logic của lưới gốc, trong đó 1.086 cần đo và 352 dùng lại phép đo cùng điều kiện. Phân loại và số rep được ấn định trước khi dùng kết quả Full.

## Cấu hình thực thi

| Thí nghiệm | Yêu cầu logic | Đo trực tiếp | Dùng lại | Vai trò |
|---|---:|---:|---:|---|
| TN01 Correctness | 2 suite | Ngoài timing | — | Bắt buộc |
| TN02 Size scaling | 444 | 444 | 0 | Bắt buộc qua 2^26, mở rộng 2^27 |
| TN03 Strong scaling | 230 | 75 | 155 | Bắt buộc. Giữ 6/10/14 và các mốc p còn lại qua dữ liệu dùng chung. |
| TN04 Weak scaling | 60 | 0 | 60 | Bắt buộc. Dùng các điểm trên đường chéo n=p×workload trong TN02. |
| TN05 Ablation | 108 | 81 | 27 | Bắt buộc. Giữ V5 và hàng hàm gốc trong phân tích, cùng các cặp đối chứng đã định trước. |
| TN06 Phase profiling | 15 | 15 | 0 | Mở rộng. Cần kiểm tra overhead bằng phép đo ghép cặp. |
| TN07 Block size | 180 | 165 | 15 | Mở rộng. Giữ toàn bộ 12 B, dùng lại điểm B mặc định. |
| TN08 Bandwidth | 95 | 0 | 95 | Bắt buộc phần effective bandwidth qua 2^26. 2^27 là mở rộng. DRAM trực tiếp cần IMC khả dụng. |
| TN09 Thread binding | 72 | 72 | 0 | Bắt buộc. Giữ false/close/spread cùng probe affinity. |
| TN10 Stream compaction | 234 | 234 | 0 | Bắt buộc. Giữ mọi tỷ lệ và cả ba phiên bản. |
| **Tổng timing** | **1.438** | **1.086** | **352** | **869 bắt buộc và 217 mở rộng** |

Các yêu cầu xuất báo cáo và các trục n, p, B, retention giữ nguyên. Lưới được rút về các phép đo vật lý độc lập theo ngữ nghĩa thực thi. Khóa tái sử dụng gồm kernel thực tế, loại driver, n, p, B nếu kernel sử dụng, bind/places, retention, cờ probe affinity, timing scope và điều kiện cùng run, seed và nhị phân. Các mốc weak scaling chỉ dùng `per_thread` làm nhãn phân tích. V0 gọi trực tiếp Blocked, no_double_buffer gọi chính V4. Đo giữ riêng cả ba policy TN09 vì có probe affinity và cần log policy thực tế, kể cả khi có tọa độ n,p trùng với scan nền.

Trong CSV, `action=measure` dùng `reps_to_run` và `warmups_to_run`; `action=reuse` trỏ trực tiếp tới `measure_id` tự sở hữu và có chi phí chạy bằng 0. Với bảng báo cáo, ánh xạ các dòng reuse về bản ghi gốc, giữ cả ID yêu cầu và ID phép đo. Các alias dùng chung rep và không cung cấp mẫu độc lập. Kết quả nguồn thiếu thì tất cả các alias tương ứng được ghi thiếu. Thống kê baseline tính bằng dữ liệu cùng run và theo đúng khóa ánh xạ.

## Cách đo đã khóa

- GCC 15.2.0 và cờ `-O3 -march=native -std=gnu11 -fopenmp`. Cùng host, kernel, libgomp và nhị phân cho một Run ID. Giữ seed dữ liệu 2026. Xáo trộn các ID `measure` theo seed 20261209, lưu manifest thứ tự cụ thể. Chạy tuần tự các tiến trình. Ấn định chỗ cắm nguồn và cấu hình nguồn điện, đóng tải nền rồi ghi điều kiện host trước phiên.
- **20 rep và 2 warm-up cho mọi phép đo mới.** Pilot chỉ có 3 rep, với 43/206 cấu hình có CV trên 20%. Việc dùng 20 đều giữ khả năng so sánh giữa các nhóm và giảm lệ thuộc vào một vài rep. Không chọn số rep hoặc bỏ cấu hình vì speedup quan sát được. CV trên 20% được gắn cờ cùng min/max, IQR và chẩn đoán; vẫn giữ cả bộ rep hợp lệ.
- Tắt dynamic, giới hạn p=16. Kiểm tra kết quả ở các điểm quy định, count compaction mỗi rep, team thực tế ở warm-up đầu. Báo median, mean, min/max, Q1/Q3, IQR, SD và CV. Đặt nhãn riêng cho `omp_scan` gồm scratch GCC và `instrumented` của TN06. Tính hiệu năng trên đúng phạm vi đo.
- Trước Full, chạy preflight ổn định theo lưới đã định trước nếu có lượt thực thi được phê duyệt. Hai block xáo trộn độc lập, mỗi block dùng Copy, Blocked, Blocked-opt, Blelloch × n=2^16,2^20 × p=4,12,14,16 × 10 rep, mỗi cấu hình có hai warm-up. Dùng false và `OMP_PLACES=threads` như phần nền. Qua gate khi đầu ra/team đúng, không có paging hoặc lỗi, và median giữa hai block chênh tối đa 25% theo tỷ lệ max/min−1 ở mọi cặp. Kiểm tra nguyên nhân ở host khi có cặp không đạt. Nếu có được nhiệt độ/xung thì lưu theo phiên. Khi thiếu telemetry, giữ giới hạn này trong diễn giải.
- Với TN06, kiểm tra riêng V5 và bản instrumented ở n=2^20, p=4 và 16, B mặc định, hai block thuận/nghịch thứ tự, mỗi cấu hình 10 rep và hai warm-up. Hai block này dùng để báo overhead theo cặp. Chiến dịch chịu trách nhiệm lưu wall-time và tổng thread-time riêng.

## Kích thước, timeout và dữ liệu thiếu

| Nhóm | Trần bắt buộc | Trần mở rộng | Ngưỡng RAM khả dụng cao nhất |
|---|---:|---:|---:|
| Seq, Blocked, Blocked-opt, Copy | 2^26 | 2^27 | 2,75 GiB ở 2^27 |
| Hillis–Steele, Blelloch, OpenMP Scan | 2^26 | 2^27 có điều kiện | 3,75 GiB ở 2^27 |
| Các đối chứng V1–V5, profiling | 2^26 | 2^26 | 1,75 GiB |
| Compaction Seq/Fused | 2^26 | 2^26 | 1,75 GiB |
| Compaction Par3 | 2^26 | 2^26 | 2,75 GiB |

“Trần” là mức thiết kế có guard theo mô hình cấp phát, tới đó mới được thử khi điều kiện đủ. Pilot chứng minh tới 2^20. Dùng min của RAM khả dụng và khoảng trống cgroup, cộng 768 MiB dự phòng. Chỉ thử OpenMP Scan ở 2^27 với GCC 15.2.0 đã đối chiếu scratch. Giữ 2^27 ngoài phần bắt buộc. Trần tuyệt đối toàn kịch bản là 2^27.

1. Gate RAM không đạt thì hoãn cấu hình và lưu snapshot. Khi swap counters tăng hoặc có major fault trong khoảng rep, cách ly toàn bộ lần thử, ghi lý do. Minor fault đơn lẻ được ghi chẩn đoán.
2. Timeout là **1.200 s/cấu hình**, tính cả khởi tạo, warm-up, rep và kiểm tra. Lưu log và kết thúc tiến trình. Cho tối đa một lần thử lại sau khi xác định vấn đề tài nguyên tạm thời, giữ nguyên tham số. Khi vẫn timeout hoặc paging thì đánh dấu thiếu theo lý do.
3. Đầu ra sai, team sai hoặc CSV lỗi khóa là lỗi nghiệm thu. Dừng nhóm liên quan để chẩn đoán, giữ log. Nếu sửa source/toolchain hoặc đổi điều kiện đo, tạo Run ID mới. Với lỗi hạ tầng đã khôi phục mà nhị phân và môi trường giữ nguyên, có thể resume trong cùng run.
4. Chỉ chấp nhận cấu hình sau khi có đủ 20 rep duy nhất, đúng team, xác thực đầu ra và kiểm tra paging. Các mục thiếu được xuất theo ID với nguyên nhân. Tính speedup khi đủ cặp baseline; nêu độ bao phủ theo TN. Công bố phần bắt buộc hoàn tất khi 869/869 phép đo trực tiếp hợp lệ và mọi alias bắt buộc ánh xạ được.

## Gắn với bộ chạy

`scripts/run.py run full` hiện lấy lưới 1.438 cấu hình từ `protocol/matrix.py`. Lệnh này chưa đọc CSV khóa và chưa vật chất hóa các alias khi tổng hợp. Trước lượt chính thức theo kịch bản khóa, bộ chạy cần đọc và kiểm tra hash CSV, thực thi đúng các ID `measure`, sinh các hàng logic theo `measure_id`, ghi coverage và kiểm tra kết quả ánh xạ trên smoke. Run Full cũ `20261208T181234Z-full-07bc228b` đã hoàn tất theo lưới cũ và là một hồ sơ độc lập. [GO/NO-GO](GO_NO_GO.md)
