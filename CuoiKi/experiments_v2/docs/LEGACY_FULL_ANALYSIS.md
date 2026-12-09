# Nghiệm thu và phân tích Full theo lưới cũ

Run `20261208T181234Z-full-07bc228b` bắt đầu 01:12:35 và kết thúc 01:38:34 ngày 09/12/2026 (UTC+7), tổng **25 phút 59 giây**. Journal ghi tạo lúc 01:12:34, ngay sau sự kiện hoàn tất Pilot có cùng timestamp, và bắt đầu cấu hình đầu tiên lúc 01:15:27 sau build và TN01. Nhật ký terminal người dùng cung cấp có hai lệnh pilot rồi full và cùng hai Run ID. Journal xác nhận thứ tự và thời điểm, không ghi tiến trình cha hoặc dòng lệnh khởi chạy. [Manifest](../runs/20261208T181234Z-full-07bc228b/manifest.json) · [State](../runs/20261208T181234Z-full-07bc228b/state.json) · [Journal](../runs/20261208T181234Z-full-07bc228b/events.jsonl)

## Tính toàn vẹn

- **1.438/1.438 cấu hình, 14.380/14.380 rep**, 2.876 warm-up theo cấu hình driver. 1.438 cặp sự kiện start/finish, không có timeout, lỗi hoặc hoãn. TN01 đạt **945/945** và **51.940/51.940**. Mọi rep có đúng team yêu cầu theo mẫu quan sát warm-up và count compaction đúng. Kernel được kiểm chứng đầu ra tại warm-up đầu và rep cuối.
- Đối chiếu từng thời gian và count với JSON cấu hình. 14.380 khóa timing, 1.260 khóa phase, 516 khóa affinity và 792 khóa places đều duy nhất. Hash source snapshot và binary khớp manifest/build. Kiểm tra tệp PNG và đọc biểu đồ strong-scaling/binding để đối chiếu với bảng số.
- GCC 15.2.0, `-O3 -march=native -std=gnu11 -fopenmp`, `_OPENMP=201511`, WSL2 kernel 6.18.58.1, i5-12500H, 16 vCPU. Seed thứ tự 20261209 và seed dữ liệu 2026. Mỗi cấu hình có 10 rep và hai warm-up, dynamic tắt, thread limit 16, `OMP_PLACES=threads`, bind false mặc định, TN09 thay bind, chờ theo mặc định libgomp. Timeout 1.200 s.
- RAM khả dụng 6,30–6,99 GiB theo snapshot trước/sau cấu hình. Max RSS 3.147.988 KiB (~3,00 GiB). Swap còn đủ 2 GiB, bộ đếm swap-in/out 0. 0 major fault, 39.735.741 minor fault ghi trong khoảng rep. Tổng thời gian tiến trình đo 1.347,61 s, tổng khu vực định thời 925,15 s, TN01 mất 166,09 s. [Raw và chẩn đoán](../runs/20261208T181234Z-full-07bc228b/raw/) · [Snapshot](../runs/20261208T181234Z-full-07bc228b/source/)

## Hoàn thành và các điểm đáng chú ý

Các cực trị là điểm khảo sát trong lưới cũ. So sánh nhanh nhất theo thời gian tuyệt đối thường chọn n nhỏ và không hàm ý cấu hình tốt nhất chung.

| TN | Hoàn thành và rep | Điểm nổi bật | Bất thường/giới hạn |
|---|---:|---|---|
| TN01 | 2/2 suite | Đủ số ca gốc và mở rộng | Phạm vi đúng theo lưới và kiểm tra của từng cấu hình, ở build tối ưu |
| TN02 | 444/444, 4.440 | Blocked-opt n=2^20 p=12 có speedup Seq cao nhất quan sát được, 5,07× | Hillis–Steele n=2^18 p=16 CV 199,1%, max 36,49 ms so với median 0,662 ms |
| TN03 | 230/230, 2.300 | Blocked-opt n=2^20 p=14 đạt 3,73× so với Seq | Blocked-opt n=2^18 p=4 CV 147,5%. p=16 tụt mạnh ở nhiều n, mức độ phụ thuộc kernel |
| TN04 | 60/60, 600 | OpenMP Scan workload 2^16/luồng p=2 đạt weak efficiency 1,069, cao nhất khi p>1 | Copy cùng workload p=8 CV 56,5% |
| TN05 | 108/108, 1.080 | Median nhỏ nhất 138,10 µs ở no_double_buffer n=2^20 p=8, cùng mã với V4 | no_simd_pragma n=2^20 p=16 CV 156,6%. V5 và original p=16 đều gần 16 ms với lưới này |
| TN06 | 15/15, 150 | Wall median thấp nhất 150,27 µs ở n=2^20 p=4 | n=2^20 p=12 CV 54,8%. Cần kiểm tra overhead độc lập trước khi dùng tỷ lệ pha |
| TN07 | 180/180, 1.800 | n=2^20 p=4 B=4.096 đạt 155,16 µs, thấp nhất toàn lưới đo | n=2^20 p=16 B=32.768 CV 200,0%. Giữ B đầy đủ và đối chiếu theo n,p |
| TN08 | 95/95, 950 | Copy n=2^16 p=2 đạt 205,16 GB/s effective, cao nhất quan sát | Copy n=2^16 p=12 CV 123,8%. Mốc ở working set nhỏ và thiếu số byte DRAM |
| TN09 | 72/72, 720 | Blocked n=2^20 p=16 close có median 137,57 µs | Blocked-opt n=2^26 p=16 spread CV 92,1%. Affinity chỉ định danh vCPU guest |
| TN10 | 234/234, 2.340 | Fused n=2^20 p=16 giữ 25% đạt 5,63× | Fused n=2^23 p=16 giữ 25% CV 92,4% |

[Thống kê](../runs/20261208T181234Z-full-07bc228b/summary/statistics.csv) · [Biểu đồ strong scaling](../runs/20261208T181234Z-full-07bc228b/figures/tn03_speedup_internal.png) · [Biểu đồ binding](../runs/20261208T181234Z-full-07bc228b/figures/tn09_binding.png)

## Biến động và đối chiếu Pilot

CV là SD mẫu chia mean theo cấu hình. Toàn run có median **6,21%**, P90 **36,69%**. **529/1.438 (36,8%)** vượt 10% và **309/1.438 (21,5%)** vượt 20%. Theo thuật toán, median/P90 là Seq 4,43/11,71%, Copy 4,35/35,01%, Blocked 5,89/38,59%, Blocked-opt 7,03/47,74%, Blelloch 6,55/29,88%, Hillis–Steele 6,80/27,40% và OpenMP Scan 7,40/29,49%. Theo n, median/P90 ở 2^16 là 8,79/77,21%, 2^20 là 15,20/47,47%, 2^23 là 4,29/23,93%, 2^26 là 3,90/14,79% và 2^27 là 3,11/6,26%. Đây là tổng hợp theo các nhóm có thành phần cấu hình khác nhau.

| p | Cấu hình | Median CV | P90 CV | Số CV>20% |
|---:|---:|---:|---:|---:|
| 1 | 212 | 4,40% | 11,66% | 7 |
| 2 | 211 | 4,23% | 17,60% | 19 |
| 4 | 247 | 6,73% | 22,38% | 31 |
| 6 | 25 | 5,05% | 29,48% | 4 |
| 8 | 247 | 5,20% | 27,88% | 41 |
| 10 | 25 | 5,26% | 29,69% | 6 |
| 12 | 199 | 5,51% | 26,52% | 36 |
| 14 | 25 | 20,62% | 39,75% | 13 |
| 16 | 247 | 27,71% | 92,03% | 152 |

Để so đúng lưới 12/14/16, dùng TN03 ở cùng n. Median µs theo thứ tự p=12/14/16 tại n=2^20 là Blocked **210/175/590**, Blocked-opt **189/162/9.602**, Blelloch **1.894/2.030/43.196**, Hillis–Steele **3.575/17.434/3.069** và OpenMP Scan **477/474/10.064**. Tại n=2^26, Blocked-opt là 39,75/40,08/188,94 ms, Blelloch 414,51/398,25/433,54 ms. Số cấu hình p=14 chỉ thuộc TN03, nên bảng CV gộp ở trên có phạm vi hẹp hơn p=12/16.

Pilot và Full cũ có cùng identity, source hash, seed dữ liệu và 206 ID cấu hình khớp. Tỷ lệ median Full/Pilot có median 0,996, P10–P90 từ 0,341× đến 1,963×. 106/206 cặp nằm trong [0,8×, 1,25×]. Số rep là 3 ở Pilot và 10 ở Full cũ. Các cặp cụ thể quanh p=16 được ghi trong [chẩn đoán nhiễu](STABILITY_DIAGNOSIS.md).

Có thể dùng Full cũ để kiểm tra dải n lớn, nguồn lực, thứ tự work và độ bao phủ của công cụ. Cần chạy lại theo lưới khóa sau khi qua gate để lập các kết luận chính thức, đặc biệt với p cao, tác động từng tối ưu, xếp hạng bind/B và phân bổ thời gian theo pha. Giữ run này như một hồ sơ độc lập.

## Chi tiết phân bố CV theo n và biến thể

| n | Số cấu hình | Median / P90 CV | Số CV>20% |
|---:|---:|---:|---:|
| 2^16 | 108 | 8,79% / 77,21% | 41 |
| 2^17 | 43 | 13,77% / 67,41% | 15 |
| 2^18 | 89 | 12,24% / 46,50% | 30 |
| 2^19 | 43 | 17,39% / 53,64% | 20 |
| 2^20 | 329 | 15,20% / 47,47% | 121 |
| 2^21 | 43 | 7,94% / 22,41% | 5 |
| 2^22 | 43 | 5,04% / 14,57% | 4 |
| 2^23 | 287 | 4,29% / 23,93% | 37 |
| 2^24 | 43 | 4,22% / 18,09% | 4 |
| 2^25 | 37 | 4,93% / 10,85% | 1 |
| 2^26 | 317 | 3,90% / 14,79% | 30 |
| 2^27 | 56 | 3,11% / 6,26% | 1 |

Median CV ở V0–V5 lần lượt 7,55%, 22,15%, 16,90%, 18,42%, 20,91%, 5,57%. Các đối chứng no_tiling, no_padding, no_simd_pragma, no_private_offsets và no_double_buffer lần lượt 7,11%, 14,97%, 9,82%, 15,64%, 17,26%. Bản instrumented có median/P90 9,10%/45,10%, Par3 4,73%/21,13% và Fused 4,97%/37,64%. Hàng Seq gộp scan và compaction, cùng có p=1. [Thống kê theo mỗi cấu hình](../runs/20261208T181234Z-full-07bc228b/summary/statistics.csv)
