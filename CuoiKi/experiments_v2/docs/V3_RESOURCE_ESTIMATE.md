# Dự toán tài nguyên V3

Số đo thực: nhóm lớn 32 tọa độ, 64 process, tổng elapsed 81.902s, RSS lớn nhất 1.502 GiB, RAM khả dụng trước đo thấp nhất 6.784 GiB. Đây là số đo mới PASSIVE/spread, hai block; không dùng ETA Full cũ. TN01 fresh smoke mất 192.0s, cộng build và startup. Đóng ứng dụng có thể thay tải nền, không bảo đảm giảm thời gian/biến động.

**Bảng dưới hoàn toàn là ngoại suy kịch bản, không là số đo Full hoặc khoảng tin cậy.** Điểm dự toán lấy mean elapsed process hai block theo kernel/n/p từ nhóm lớn; ánh xạ p gần nhất trong 4/12/14/16, tuyến tính n (Blelloch thêm log n), sàn process 10ms. Kernel chưa đo dùng Blocked-opt làm proxy: Seq/omp_scan ×2, Hillis ×4·log2(n)/23, compact ×3, instrumented ×2, ablation ×1. TN07 thêm max(1,32768/B) để dự phòng số tile/barrier. Phân bổ này có tính giả định mạnh, đặc biệt p=1/2, B nhỏ, compaction, Hillis và n=2^27. Khoảng 0,5–3 lần chỉ là phân tích nhạy cảm, không bảo đảm thời gian nằm trong đó; có thể vượt đáng kể. Không gọi các proxy là số đo.

| Scope | Nguồn | Rep | Warm-up | Điểm phút | Kịch bản phút | Array GiB + reserve |
|---|---|---|---|---|---|---|
| required | 869 | 17380 | 3476 | 20.6 | 10.3–61.8 | 2.000 + 0.750 |
| extension-no-tn06 | 202 | 4040 | 808 | 34.1 | 17.1–102.3 | 3.000 + 0.750 |
| tn06 | 15 | 300 | 60 | 0.4 | 0.2–1.3 | 1.000 + 0.750 |
| combined | 1071 | 21420 | 4284 | 54.7 | 27.4–164.1 | 3.000 + 0.750 |
| all | 1086 | 21720 | 4344 | 55.1 | 27.6–165.4 | 3.000 + 0.750 |

Cộng TN01/build/sampler vào các dự toán trên; timeout mỗi process 1.200s là guard lỗi, không là ETA. Chỉ 32 tọa độ đại diện trực tiếp trong 1.086 nguồn (2,95%); nhóm lớn chưa kiểm chứng mọi thuật toán/tier. Tách các Run ID này khỏi benchmark chính thức; không dùng làm baseline speedup chính thức. Required tối đa array 2 GiB +768MiB; extension tối đa 3 GiB +768MiB. Guard RAM/cgroup kiểm tra lại trước từng cấp phát, n=2^27 và Par3 vẫn có thể bị hoãn. Telemetry/WIndows/WSL dùng thêm RAM ngoài ước lượng array.
