# Nghiệm thu Pilot trên i5-12500H

Nguồn phân tích là Pilot mới nhất, `20261208T180927Z-pilot-15ad48ea`, ngày 09/12/2026 (UTC+7). Giao thức của run dùng GCC 15.2.0, kernel WSL2 6.18.58.1, seed dữ liệu 2026, hai warm-up và ba rep mỗi cấu hình. Các số đo trong báo cáo dùng để đánh giá chất lượng phép đo và chuẩn bị chiến dịch. [Manifest Pilot](../runs/20261208T180927Z-pilot-15ad48ea/manifest.json)

## Tính toàn vẹn

| Hạng mục | Kết quả |
|---|---|
| Lưới kế hoạch và bản ghi đã chấp nhận | 206/206 cấu hình. Journal có 206 lần bắt đầu và 206 lần hoàn tất. |
| Lượt đo | 618/618 rep. Giao thức gọi thêm 412 warm-up, không ghi chúng vào bảng timing. |
| Lỗi, timeout, thiếu hoặc hoãn | 0 ở cả bốn nhóm. Mọi khóa trong lịch có bản ghi đã chấp nhận. |
| Tính duy nhất | 618 khóa (Run ID, cấu hình, rep) riêng biệt. Đã đối chiếu từng thời gian và count giữa CSV với JSON cấu hình. 60 mẫu phase, 126 dòng affinity và 198 dòng places đều có khóa duy nhất trong bảng tương ứng. |
| Kiểm tra kết quả | Legacy 945/945 và extended 51.940/51.940. Mọi cấu hình đã qua kiểm tra đầu ra ở warm-up đầu và rep cuối theo driver. Compaction có count đúng kỳ vọng ở mọi rep. ASan/UBSan có ở smoke trước đó. Pilot dùng build tối ưu. |
| Cỡ team | p yêu cầu và p thực tế khớp ở 618/618 rep. Các cỡ đo chính là 1, 4, 16. Runtime quan sát team trong warm-up đầu. TN01 bao gồm cả p=12 và p=14 để kiểm tra tính đúng. |
| RAM và swap | RAM khả dụng trước/sau cấu hình từ 6,77 đến 6,98 GiB, peak RSS cao nhất 71.260 KiB (~69,6 MiB). Swap 2 GiB còn trống trong toàn bộ snapshot. Bộ đếm swap-in/swap-out đều 0. |
| Paging | 0 major fault và 420 minor fault cộng dồn theo chẩn đoán của các tiến trình trong khoảng các rep. |
| Thời gian | 3 phút 05 giây theo state (01:09:28–01:12:33 giờ Việt Nam). TN01 mất 162,45 s, tổng elapsed của các tiến trình benchmark 9,07 s, tổng thời gian kernel của 618 rep là 2,51 s. |

[State](../runs/20261208T180927Z-pilot-15ad48ea/state.json) · [Journal](../runs/20261208T180927Z-pilot-15ad48ea/events.jsonl) · [Timing CSV](../runs/20261208T180927Z-pilot-15ad48ea/raw/timings.csv) · [Diagnostics](../runs/20261208T180927Z-pilot-15ad48ea/raw/diagnostics.csv)

## Đọc nhanh TN01–TN10

Các thời gian dưới đây là median của ba rep, tính bằng µs trừ nơi ghi đơn vị khác. Speedup dùng mốc của đúng TN. Các thay đổi hiệu năng được diễn giải trong phạm vi n và p đã đo.

| TN và câu hỏi | Lưới Pilot và số đo | Xu hướng, mức hỗ trợ và việc cần làm trước Full |
|---|---|---|
| **TN01 Correctness.** Các kernel và đối chứng có cho kết quả đúng ở ca biên? | Hai suite đạt 945/945 và 51.940/51.940. Extended có n=0, đầu vào có dấu, bốn B, compaction sáu tỷ lệ, p tới 16. | Hỗ trợ tính đúng trên lưới kiểm thử. Tiếp tục kiểm tra theo cấu hình và kiểm tra guard ở kích cỡ lớn theo từng thuật toán. |
| **TN02 Size scaling.** Khi nào Scan song song hòa vốn? | 38 cấu hình, n=2^16 và 2^20, sáu Scan và Copy. Ở p=4, Blocked đạt 4,78× và 1,77× so với Seq tại hai n. OpenMP Scan ở p=4 đạt 2,92× và 0,97×. | Có thắng/thua khác nhau theo n, p và kernel. Hai điểm n chưa đủ chốt điểm hòa vốn. Giữ lưới n và Copy riêng, yêu cầu độ ổn định cao hơn ở p lớn. |
| **TN03 Strong scaling.** Tăng p cùng n hiệu quả đến đâu? | 32 cấu hình, n=2^16 và 2^20. Với Blocked-opt tại n=2^20, p=4 đạt 1,87× so với Seq, 2,37× nội tại, efficiency nội tại 59,3% và ~3,26 tỷ phần tử/s. p=16 có median 16,00 ms so với 0,32 ms ở p=4. | Có lợi ích ở p=4, scaling đơn điệu chưa được hỗ trợ. Giữ p=12,14,16 để phân biệt xu hướng và kiểm tra nhiễu. |
| **TN04 Weak scaling.** Thời gian có ổn định khi n/p giữ cố định? | 24 cấu hình. Với n/p=2^16 tại p=1,4,16, weak efficiency của Blocked là 1,00/0,92/0,16, Hillis–Steele 1,00/0,29/0,07. n/p=2^20 mới có p=1. | Blocked có dấu hiệu duy trì thời gian đến p=4 ở mức nhỏ, hiệu suất giảm đến p=16. Giữ đủ hai mức workload và năm mốc p. |
| **TN05 Ablation.** Mỗi biến thể thay đổi chi phí đến đâu? | 24 cấu hình, n=2^20, p=4,16. V5/original là 265,78/323,14 µs ở p=4 và 15.996,63/4.467,79 µs ở p=16. | Dấu chênh lệch đổi theo p. Đối chứng cùng mã V4 cho kết quả khác mạnh ở p=16. Chưa hỗ trợ kết luận riêng cho từng tối ưu. Kiểm tra assembly và ghép lại baseline theo [phân tích chuyên sâu](PILOT_FINDINGS.md). |
| **TN06 Profiling.** Reduce, offset, scan và barrier tốn bao nhiêu? | Hai cấu hình, n=2^20, p=4,16. Wall median 179,50 µs và 9,56 ms. Tổng thời gian barrier theo các luồng lần lượt 55,04 µs và 55,38 ms. | Có tín hiệu thời gian barrier lớn ở p=16 trong bản đo pha. Chưa tách được overhead do timer và nhiễu giữa các lượt chạy. Cần cặp V5/đo pha cùng khối điều kiện. |
| **TN07 Block size.** B ảnh hưởng thế nào? | Sáu cấu hình, n=2^20, p=4,16, B=512/32.768/1.048.576. p=4 cho 410/275/1.383 µs, p=16 cho 249/15.991/4.755 µs. | Có độ nhạy theo B, thứ tự thay đổi theo p. Chưa chốt B tối ưu. Giữ toàn bộ lưới B đã định trước và tái sử dụng điểm B mặc định. |
| **TN08 Bandwidth.** Scan đạt mức nào so với Copy? | 20 cấu hình ở hai n. Tại n=2^20, p=4, Copy 116,96 GB/s effective, Blocked-opt 74,75 GB/s. Copy p=16 đạt 2,10 GB/s effective. | Chỉ hỗ trợ so sánh effective bandwidth trong điều kiện đo. n lớn nhất Pilot có in/out 16 MiB, gần L3 18 MiB. Cần vùng lớn hơn cache và ghi giới hạn PMU trước khi diễn giải. |
| **TN09 Binding.** false, close và spread ảnh hưởng thế nào? | 18 cấu hình, n=2^20. Blocked-opt p=16 ở false/close/spread lần lượt 15.995/148/134 µs. Với p=4, ba điểm tương ứng 183/152/266 µs. | Affinity guest khớp policy. Có tín hiệu bind ảnh hưởng mạnh ở p=16, còn thứ tự close/spread phụ thuộc p. Giữ cả ba policy và so trong cùng lưới, tránh suy ra ánh xạ nhân vật lý. |
| **TN10 Compaction.** Tỷ lệ giữ lại ảnh hưởng Seq/Par3/Fused thế nào? | 42 cấu hình, n=2^20. Ở 50%, Seq 3.768 µs, Par3/Fused p=4 là 2.771/2.006 µs, Fused đạt 1,88×. Ở p=16, Fused đạt 4,87× tại 50% và 0,043× tại 100%. | Fused thắng ở nhiều điểm và thứ tự khác theo tỷ lệ/p. Cần giữ mọi tỷ lệ, cùng đầu vào, kiểm tra count/thứ tự và kiểm soát nhiễu. |

[Thống kê Pilot](../runs/20261208T180927Z-pilot-15ad48ea/summary/statistics.csv) · [Dữ liệu phase](../runs/20261208T180927Z-pilot-15ad48ea/summary/phase_totals.csv) · [Affinity](../runs/20261208T180927Z-pilot-15ad48ea/raw/affinity.csv)
