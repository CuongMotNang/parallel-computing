# Preflight ổn định theo tiêu chí khóa

**FAIL, 17/32 cặp đạt ngưỡng**, dù đã hoàn tất **64/64 lượt cấu hình và 640/640 rep**. Hai block dùng seed 2026120901 và 2026120902, n=2^16/2^20, p=4/12/14/16, Copy/Blocked/Blocked-opt/Blelloch, 10 rep và hai warm-up mỗi lượt. Hai block có cùng seed dữ liệu 2026, `OMP_PROC_BIND=false`, `OMP_PLACES=threads`, wait mặc định, dynamic tắt. Kiểm tra đầu ra và team đúng, không lỗi, timeout, hoãn, major fault hoặc thay đổi swap. Hai suite TN01 chạy bổ sung sau các lượt chẩn đoán, đạt 945/945 và 51.940/51.940 trong tổng 242,61 s.

Tiêu chí đã khóa là **max(median₁,median₂)/min(median₁,median₂) − 1 ≤25%**. Bảng liệt kê đủ 15 điểm vượt ngưỡng, đơn vị median là µs.

| Kernel | n | p | Block 1 | Block 2 | Chênh lệch |
|---|---:|---:|---:|---:|---:|
| Copy | 2^16 | 4 | 3,13 | 9,78 | 212,91% |
| Copy | 2^16 | 16 | 4.072,90 | 6.846,65 | 68,10% |
| Copy | 2^20 | 4 | 141,36 | 717,99 | 407,91% |
| Copy | 2^20 | 12 | 465,42 | 139,80 | 232,92% |
| Copy | 2^20 | 14 | 2.718,47 | 256,56 | 959,59% |
| Blocked | 2^20 | 12 | 470,63 | 358,39 | 31,32% |
| Blocked | 2^20 | 14 | 472,98 | 4.279,36 | 804,77% |
| Blocked | 2^20 | 16 | 10.874,78 | 6.179,65 | 75,98% |
| Blocked-opt | 2^16 | 14 | 14,78 | 22,34 | 51,14% |
| Blocked-opt | 2^16 | 16 | 22,33 | 9.368,73 | 41.860,48% |
| Blocked-opt | 2^20 | 16 | 386,90 | 6.644,24 | 1.617,28% |
| Blelloch | 2^16 | 4 | 70,29 | 96,67 | 37,53% |
| Blelloch | 2^16 | 16 | 58,64 | 21.656,71 | 36.830,37% |
| Blelloch | 2^20 | 14 | 3.890,76 | 5.032,06 | 29,33% |
| Blelloch | 2^20 | 16 | 6.250,26 | 73.259,23 | 1.072,10% |

Ở p=4/12/14/16, số cặp đạt lần lượt là 5/8, 6/8, 4/8, 2/8. Phạm vi sai lệch có cả p=4. Chưa đủ căn cứ đổi baseline từ thử nghiệm wait/bind một điểm hoặc chấp nhận chỉ một số điểm đã ổn định. [So sánh đầy đủ](../runs/20261208T235406Z-validation-dd500069/stability.csv) · [Manifest block 1](../runs/20261208T235406Z-validation-dd500069/stability-1/manifest.json) · [Manifest block 2](../runs/20261208T235406Z-validation-dd500069/stability-2/manifest.json)
