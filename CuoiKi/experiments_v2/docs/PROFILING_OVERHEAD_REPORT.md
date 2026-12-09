# Hiệu chỉnh overhead TN06

Đã thực hiện **8/8 lượt cấu hình**, **80/80 rep** và 16 warm-up theo giao thức. n=2^20, p=4/16, B=32.768, chế độ wait mặc định và bind false. Mỗi p chạy V5 → instrumented ở block 1, đảo thứ tự ở block 2. Đầu ra, team và paging đều qua guard. Tỷ lệ dùng `t_instrumented/t_V5 − 1`. Hàng “theo rep” ghép cùng chỉ số rep giữa hai tiến trình trong từng block, dùng để mô tả phân tán. Hai kernel chạy tuần tự.

| Block | p | V5 median (µs) | Instrumented median (µs) | Tỷ lệ hai median | Median theo rep [Q1 đến Q3] |
|---:|---:|---:|---:|---:|---:|
| 1 | 4 | 1.421,51 | 973,95 | −31,48% | −23,46% [−45,52% đến +34,03%] |
| 2 | 4 | 877,87 | 1.091,97 | +24,39% | +19,44% [−0,40% đến +79,26%] |
| 1 | 16 | 802,45 | 344,32 | −57,09% | −75,73% [−89,20% đến −34,64%] |
| 2 | 16 | 11.813,73 | 582,28 | −95,07% | −92,56% [−96,47% đến −86,98%] |

**NO-GO cho TN06 định lượng.** Dấu đổi ở p=4, độ phân tán lớn và baseline p=16 lệch khoảng 14,72× giữa hai block. Các tỷ lệ âm mô tả lượt đo và chưa ước lượng được chi phí instrumentation. Chỉ lưu dữ liệu per-thread để chẩn đoán. Khi có điều kiện ổn định, lặp phép ghép cặp và báo wall-time riêng với tổng thread-time. [Bảng overhead](../runs/20261208T235406Z-validation-dd500069/profiling.csv)
