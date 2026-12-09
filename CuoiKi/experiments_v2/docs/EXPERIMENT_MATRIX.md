# Ma trận mười thí nghiệm

`protocol/matrix.py` sinh các cấu hình thực thi. Một cấu hình định thời có khóa theo thí nghiệm, kernel, n, p, B, policy, places, workload/luồng và tỷ lệ. Cấu hình trùng tọa độ giữa hai thí nghiệm vẫn là phép đo độc lập vì mỗi thí nghiệm có baseline riêng.

| TN | Ma trận chính thức | Cấu hình đo |
|---|---|---:|
| TN01 Correctness | Hai bộ legacy và extended. ASan/UBSan tùy chọn, chạy lại cùng bộ ca. | 2 bộ |
| TN02 Size scaling | 12 giá trị n = 2^16…2^27. Seq ở p=1, năm scan song song và Copy ở p = 1, 2, 4, 8, 12, 16. | 444 |
| TN03 Strong scaling | n = 2^16, 2^18, 2^20, 2^23, 2^26. Seq ở p=1, năm scan song song ở p = 1, 2, 4, 6, 8, 10, 12, 14, 16. | 230 |
| TN04 Weak scaling | n/p = 2^16 hoặc 2^20, p = 1, 2, 4, 8, 16. Năm scan song song và Copy. | 60 |
| TN05 Ablation | n = 2^20, 2^23, 2^26. p = 4, 8, 16. V0–V5, năm đối chứng bỏ từng kỹ thuật và một hàng Blocked-opt gốc, B=32.768. | 108 |
| TN06 Phase profiling | Bản đo pha của V5, n = 2^20, 2^23, 2^26, p = 2, 4, 8, 12, 16. | 15 |
| TN07 Block size | Blocked-opt, n = 2^20, 2^23, 2^26, p = 2, 4, 8, 12, 16, B = 2^9…2^20 (12 mức). | 180 |
| TN08 Bandwidth | n = 2^16, 2^20, 2^23, 2^26, 2^27. Seq ở p=1, Blocked, Blocked-opt và Copy ở p = 1, 2, 4, 8, 12, 16. | 95 |
| TN09 Binding | Blocked và Blocked-opt, n = 2^20, 2^26, p = 1, 2, 4, 8, 12, 16, bind false/close/spread, `OMP_PLACES=threads`. | 72 |
| TN10 Compaction | n = 2^20, 2^23, 2^26, tỷ lệ 0%, 10%, 25%, 50%, 75%, 100%. Seq ở p=1, Par3 và Fused ở p = 1, 2, 4, 8, 12, 16. | 234 |
| **Tổng định thời** | **14.380 rep đo và 2.876 warm-up ở mặc định 10 rep** | **1.438** |

Tại n=2^27 có 56 cấu hình dự kiến trong TN02 và TN08. Số hoàn thành phụ thuộc điều kiện bộ nhớ tại thời điểm từng cấu hình. Tất cả các cấu hình mặc định dùng B=32.768 phần tử trừ TN07. Giá trị B ở các kernel không nhận B chỉ dùng như metadata nhất quán.

## TN05 · đối chứng

| Tên | Tiling | Padding | SIMD pragma | Offset | Bộ đệm tổng |
|---|---|---|---|---|---|
| V0 | Chia cả mảng một lần | – | – | single | 1 |
| V1 | Có | – | – | single | 1 |
| V2 | Có | Có | – | single | 1 |
| V3 | Có | Có | Có | single | 1 |
| V4 | Có | Có | Có | Mỗi luồng | 1 |
| V5 | Có | Có | Có | Mỗi luồng | 2 |
| no_tiling | Chia cả mảng một lần | Có | Có | Mỗi luồng | 2 |
| no_padding | Có | – | Có | Mỗi luồng | 2 |
| no_simd_pragma | Có | Có | – | Mỗi luồng | 2 |
| no_private_offsets | Có | Có | Có | single | 2 |
| no_double_buffer | Có | Có | Có | Mỗi luồng | 1, cùng mã với V4 |

V0 gọi đúng hàm Blocked gốc. V5 giữ thứ tự các tile, offset, carry, hai buffer xen kẽ và một barrier mỗi tile của Blocked-opt. Bảng scratch của V5 có phạm vi từng lần gọi và căn lề 64 byte tường minh. Giữ hàng Blocked-opt gốc để quan sát chênh lệch giữa hai cài đặt. Hàng no_double_buffer đo riêng với nhãn đối chứng đầy đủ và gọi đúng mã V4, nên hai hàng không phải là hai kỹ thuật khác nhau.

V1–V3 dùng một barrier sau reduce và barrier ngầm của single để công bố offset. Offset và tổng khối ở hai mảng riêng. Lần single kế tiếp bắt đầu sau khi mọi luồng đã đọc offset cũ và tới barrier sau reduce của tile kế. V4 dùng barrier sau local scan trước khi tái sử dụng bộ đệm tổng, V5 dùng barrier của tile xen kẽ để bảo vệ lần tái sử dụng. Bản no_private_offsets giữ barrier ngầm bắt buộc của single.

## Lưới kiểm tra trước chiến dịch

- **Smoke** dùng các n nhỏ đến 4.099, tối đa 6 luồng khi đo và 16 trong TN01. Phủ cả chín TN có dữ liệu timing, với hai rep mỗi cấu hình mặc định.
- **Pilot** có 206 cấu hình con của ma trận chính thức, n ≤ 2^20 và p trong {1, 4, 16} khi thuộc lưới TN tương ứng. TN07 thử B = 512, 32.768, 1.048.576. Pilot tạo Run ID độc lập, mặc định ba rep.
