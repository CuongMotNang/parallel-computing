# Preflight xác nhận độc lập

**FAIL: 12/32 cặp đạt.** Đã hoàn tất **64/64 cấu hình, 640/640 rep và 128 warm-up theo lịch**. Output và team đạt. Không cấu hình lỗi, timeout, thiếu hoặc bị hoãn, không major fault hoặc thay đổi swap.

Policy ứng viên khóa trước xác nhận là `OMP_WAIT_POLICY=PASSIVE`, `OMP_PROC_BIND=close`, `OMP_PLACES=threads`. Hai block xác nhận dùng seed 2026120921 và 2026120922, khác seed khảo sát. Mỗi block chạy bốn kernel × hai n × p=4/12/14/16, 10 rep và hai warm-up. Median gap trên 32 cặp là **28,98%**, P90 **75,27%**. Số cặp đạt theo p=4/12/14/16 tương ứng **4/8, 5/8, 1/8, 2/8**.

## Toàn bộ 20 cặp vượt ngưỡng 25%

| Kernel | n | p | Median block 1 (µs) | Median block 2 (µs) | Gap |
|---|---:|---:|---:|---:|---:|
| Copy | 2^16 | 4 | 180,97 | 69,86 | 159,05% |
| Copy | 2^16 | 12 | 499,63 | 282,68 | 76,75% |
| Copy | 2^16 | 16 | 565,78 | 306,25 | 84,74% |
| Copy | 2^20 | 4 | 1.425,18 | 896,97 | 58,89% |
| Copy | 2^20 | 14 | 1.437,14 | 1.141,54 | 25,89% |
| Blocked | 2^16 | 4 | 344,50 | 263,67 | 30,66% |
| Blocked | 2^16 | 14 | 1.117,13 | 694,28 | 60,91% |
| Blocked | 2^16 | 16 | 1.222,59 | 882,47 | 38,54% |
| Blocked | 2^20 | 14 | 1.948,14 | 1.552,69 | 25,47% |
| Blocked | 2^20 | 16 | 2.400,62 | 1.596,08 | 50,41% |
| Blocked-opt | 2^16 | 14 | 757,53 | 417,21 | 81,57% |
| Blocked-opt | 2^16 | 16 | 452,63 | 614,95 | 35,86% |
| Blocked-opt | 2^20 | 12 | 2.247,14 | 1.648,78 | 36,29% |
| Blocked-opt | 2^20 | 14 | 2.424,73 | 1.904,54 | 27,31% |
| Blelloch | 2^16 | 14 | 9.695,84 | 6.342,42 | 52,87% |
| Blelloch | 2^16 | 16 | 9.489,90 | 7.257,59 | 30,76% |
| Blelloch | 2^20 | 4 | 10.388,19 | 15.513,40 | 49,34% |
| Blelloch | 2^20 | 12 | 16.583,63 | 11.829,97 | 40,18% |
| Blelloch | 2^20 | 14 | 16.258,46 | 12.993,02 | 25,13% |
| Blelloch | 2^20 | 16 | 19.594,75 | 12.101,04 | 61,93% |

## Nhóm workload lớn và TN06

**Chưa chạy.** Trình điều phối dừng mở rộng đo sau khi xác định preflight FAIL. Nhóm n=2^23 và 2^26 đã định trước trong protocol chẩn đoán, chỉ chạy sau khi xác nhận nền và qua guard RAM. TN06 giữ trạng thái chưa nghiệm thu theo báo cáo overhead cũ. Không lặp lại preflight với ứng viên khác trong phiên này. [Bảng đủ 32 cặp](../runs/20261209T004217Z-stability-v2-a0f6d96c/confirmation.csv) · [Block 1](../runs/20261209T004217Z-stability-v2-a0f6d96c/confirm-1/manifest.json) · [Block 2](../runs/20261209T004217Z-stability-v2-a0f6d96c/confirm-2/manifest.json) · [Quyết định máy đọc](../runs/20261209T004217Z-stability-v2-a0f6d96c/decision.json)
