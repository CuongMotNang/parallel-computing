# Khảo sát lựa chọn wait policy và binding

Lưới gồm Copy, Blocked, Blocked-opt và Blelloch × n=2^16, 2^20 × p=4,16, hai block, 5 rep và hai warm-up. Đủ **224 lượt cấu hình, 1.120 rep và 448 warm-up theo lịch**. Cỡ team và đầu ra đều qua kiểm tra. Không lỗi, timeout, major fault hoặc thay đổi swap. Cùng seed dữ liệu 2026, cờ biên dịch và `OMP_PLACES=threads` cho tất cả policy.

Quy tắc đã lưu trước khi chạy: loại policy thiếu dữ liệu hợp lệ hoặc lỗi output, team, paging, sau đó ưu tiên số cặp có chênh median ≤25% nhiều hơn, P90 gap nhỏ hơn, median gap nhỏ hơn, rồi thứ tự policy trong protocol. Mỗi block dùng seed thứ tự riêng 2026120911 và 2026120912. Thứ tự policy và cấu hình được xáo trộn với seed ghi trong hồ sơ.

| Policy | Cặp đạt | Median / P90 gap | Median CV | Median IQR (µs) | Context switch tự nguyện / không tự nguyện | Rep gần 8 / 16 ms |
|---|---:|---:|---:|---:|---:|---:|
| Baseline, wait mặc định / false | 7/16 | 39,08% / 151,03% | 29,37% | 355,80 | 752 / 452 | 12 / 12 |
| ACTIVE / false | 2/16 | 74,87% / 535,79% | 30,60% | 625,06 | 636 / 401 | 14 / 5 |
| ACTIVE / close | 7/16 | 57,52% / 7.552,52% | 33,21% | 51,53 | 496 / 151 | 1 / 0 |
| ACTIVE / spread | 4/16 | 68,22% / 29.972,22% | 32,38% | 158,85 | 541 / 293 | 1 / 0 |
| PASSIVE / false | 8/16 | 24,14% / 65,49% | 23,65% | 310,49 | 26.625 / 3 | 0 / 0 |
| **PASSIVE / close** | **9/16** | **19,62% / 72,66%** | **23,87%** | **491,01** | **26.675 / 24** | **1 / 2** |
| PASSIVE / spread | 5/16 | 30,27% / 105,16% | 29,40% | 463,56 | 26.657 / 14 | 3 / 0 |

Gap = max(median₁, median₂)/min(median₁, median₂) − 1. CV là SD mẫu chia mean, IQR tính từ Q3−Q1, bảng lấy median CV và IQR trên 32 lượt cấu hình của mỗi policy. Context switch cộng theo tiến trình đầy đủ, gồm khởi tạo, warm-up và xác thực. Hai cửa sổ bất thường là ±0,15 ms quanh 8 ms hoặc 16 ms. Đếm trên 160 rep mỗi policy. Các phần trăm gap rất lớn xuất hiện khi một block có median cỡ µs và block kia chậm hơn nhiều.

**Chọn PASSIVE / close để xác nhận** vì 9/16 là tỷ lệ đạt cao nhất, 56,25%. Quyết định dựa trên tính lặp lại. Các policy đứng thấp hơn vẫn được giữ trong CSV, gồm mọi cặp trượt, kết quả theo từng kernel/n/p, CV, IQR, context switch, team và RAM. Dữ liệu khảo sát phục vụ chọn ứng viên. [Khóa trước khảo sát](../runs/20261209T004217Z-stability-v2-a0f6d96c/selection-lock.json) · [Xếp hạng](../runs/20261209T004217Z-stability-v2-a0f6d96c/selection.json) · [Tất cả 112 cặp](../runs/20261209T004217Z-stability-v2-a0f6d96c/survey-pairs.csv) · [Tất cả 224 lượt](../runs/20261209T004217Z-stability-v2-a0f6d96c/survey-statistics.csv)
