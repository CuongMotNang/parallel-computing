# Dự trù theo ma trận khóa

Nguồn hiệu chỉnh thời gian duy nhất là [Pilot](../runs/20261208T180927Z-pilot-15ad48ea/raw/diagnostics.csv). Các con số dưới đây áp dụng cho ma trận khóa, với hai warm-up và 20 rep trong mỗi phép đo.

| Phần | Phép đo độc lập | Rep định thời | Warm-up | Tổng lần gọi có warm-up/rep |
|---|---:|---:|---:|---:|
| Bắt buộc | 869 | 17.380 | 1.738 | 19.118 |
| Mở rộng | 217 | 4.340 | 434 | 4.774 |
| **Tổng** | **1.086** | **21.720** | **2.172** | **23.892** |

352 yêu cầu dùng lại có chi phí chạy bằng 0. Hai suite TN01 chạy một lần mỗi run, mất **162,45 s** theo Pilot. Tiến trình của mỗi cấu hình còn bao gồm cấp phát, first-touch, kiểm tra đầu ra sau warm-up đầu và sau lượt đo cuối. Pilot gộp các bước này với startup và warm-up vào elapsed theo tiến trình. Thời lượng riêng của warm-up chưa có số đo. Lưới preflight ổn định được dự trù riêng gồm 64 lượt cấu hình, 640 rep và 128 warm-up. Hiệu chỉnh profiling bổ sung 8 lượt cấu hình, 80 rep và 16 warm-up. Các lượt này nằm ngoài ma trận chính thức.

## Thời gian có căn cứ

Với từng phép đo khóa trùng **đúng điều kiện thực thi** đã có trong Pilot, dùng `elapsed_tiến_trình_Pilot + 17 × mean_rep_Pilot` để dự trù chuyển từ 3 lên 20 rep. Nếu có nhiều cấu hình Pilot cùng điều kiện, lấy median của các dự trù đó. Mô hình giữ nguyên overhead đo được của hai warm-up và các bước ngoài vùng định thời. Đây là dự trù từng phần trong điều kiện tương tự Pilot và nhạy với nhiễu ở p=16.

| Phần | Có đối chứng Pilot | Tổng elapsed tiến trình đã hiệu chỉnh | Chưa đủ dữ liệu để ước tính |
|---|---:|---:|---:|
| Bắt buộc | 122/869 | 12,92 s | 747 |
| Mở rộng | 6/217 | 0,81 s | 211 |
| **Tổng** | **128/1.086** | **13,73 s** | **958** |

Khi chọn min/max giữa các phép đo Pilot cùng điều kiện thay vì median, tổng dự trù của phần có đối chứng là 12,56–15,07 s. Phần đã có căn cứ gồm **khoảng 176 s** nếu cộng TN01 và thời gian tiến trình đã hiệu chỉnh. Build, orchestration, xuất báo cáo, preflight và 958 phép đo ngoài miền đối chứng chưa nằm trong số đó. **Chưa khóa được tổng thời gian Full từ Pilot.** Pilot chỉ có n≤2^20 và p=1/4/16. Đặc biệt còn thiếu dữ liệu n vượt cache và dải 12→14→16 cần cho dự trù. Thời gian thực tế của run Full cũ không dùng để hiệu chỉnh mô hình Pilot.

## Cấu hình có khả năng chi phối

- Trong Pilot, elapsed tiến trình cao nhất là TN07 Blocked-opt, B=512, n=2^20, p=16 (0,332 s), tiếp theo là TN03 Blelloch, n=2^20, p=16 (0,320 s), TN02 Blelloch, n=2^16, p=16 (0,281 s) và TN03 Blelloch, n=2^16, p=16 (0,268 s). Đây là số đo của tiến trình đầy đủ và thứ tự có thể đổi khi giảm nhiễu.
- Theo work và lượt truy cập logic, ưu tiên lập ngân sách cho Hillis–Steele ở 2^26/2^27, Blelloch ở kích thước lớn, Blocked-opt với B nhỏ và Par3 ở n=2^26. Mô hình Hillis–Steele ở 2^27 là khoảng **84 GiB truy cập logic/lời gọi**, ~1,80 TiB cho 22 lời gọi mỗi cấu hình. Đây là chỉ báo về khối lượng, không phải số byte DRAM hoặc dự báo thời gian. Cần thêm phép đo đại diện ở n vượt L3 trong một lượt hiệu chỉnh riêng được phép trước khi đưa ETA tổng.

## RAM và dung lượng

- Trần footprint mảng chính là **2 GiB** trong lưới bắt buộc, gồm Par3 ở n=2^26. Phần mở rộng đạt **3 GiB** với Hillis–Steele, Blelloch hoặc OpenMP Scan ở 2^27. Sau khi cộng 768 MiB, yêu cầu RAM khả dụng cao nhất lần lượt **2,75 và 3,75 GiB**. Chỉ một cấu hình chạy tại một thời điểm. [Chi tiết ngưỡng từng cấu hình](FINAL_EXPERIMENT_MATRIX.csv)
- Pilot chiếm **2,61 MiB**, trong đó hình 1,29 MiB, dữ liệu raw 183 KiB và JSON cấu hình 288 KiB. Kịch bản khóa tạo 21.720 dòng timing, 2.520 dòng per-thread phase và 516 dòng affinity nếu chạy đủ mở rộng. Dự phòng **32–64 MiB** cho một run gồm snapshot, binary, logs, CSV/JSON và biểu đồ nhiều panel. Retry và log chẩn đoán có thể làm dung lượng tăng.
