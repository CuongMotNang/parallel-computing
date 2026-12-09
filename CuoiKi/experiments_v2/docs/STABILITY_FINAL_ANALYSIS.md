# Tổng hợp cuối về độ ổn định

Phân tích ngày 09/12/2026, đọc dữ liệu đã có. Bốn run mới nhất có đủ manifest, source snapshot, build hash, selection-lock, selection, decision, hai block confirmation, survey, host telemetry và diagnostics. Đã đối chiếu số đo JSON với cơ chế validation của runner, kiểm tra hash snapshot/nhị phân và lịch cấu hình. Các kết luận dưới đây là khảo sát trên WSL2 của máy này.

## Sáu lần xác nhận

Gap = max(median block 1, median block 2)/min(median block 1, median block 2) − 1. Một cặp đạt khi Gap ≤25% cùng điều kiện dữ liệu hợp lệ.

| Run | Policy xác nhận | Cặp đạt | Median Gap | P90 Gap |
|---|---|---:|---:|---:|
| 20261208T235406Z-validation-dd500069 | Wait mặc định, false | 17/32 | 23,63% | 1.060,85% |
| 20261209T004217Z-stability-v2-a0f6d96c | PASSIVE/close | 12/32 | 28,98% | 75,27% |
| 20261209T011636Z-stability-v2-2a53f95a | PASSIVE/close | 21/32 | 14,31% | 43,53% |
| 20261209T012017Z-stability-v2-080bbcf1 | PASSIVE/spread | 27/32 | 3,66% | 31,84% |
| 20261209T012048Z-stability-v2-b332480e | ACTIVE/close | 22/32 | 8,29% | 459,28% |
| 20261209T012226Z-stability-v2-372a0b37 | PASSIVE/spread | 29/32 | 4,76% | 22,46% |

Cả sáu hồ sơ vẫn NO-GO theo giao thức yêu cầu 32/32. Chuỗi kết quả thay đổi policy và điều kiện theo phiên, nên chưa thể coi là tiến trình cải thiện đơn điệu của một môi trường cố định. Lượt 29/32 có P90 dưới 25% nhưng vẫn có ba điểm vượt ngưỡng.

[Preflight đầu](../runs/20261208T235406Z-validation-dd500069/stability.csv) · [12/32](../runs/20261209T004217Z-stability-v2-a0f6d96c/confirmation.csv) · [21/32](../runs/20261209T011636Z-stability-v2-2a53f95a/confirmation.csv) · [27/32](../runs/20261209T012017Z-stability-v2-080bbcf1/confirmation.csv) · [22/32](../runs/20261209T012048Z-stability-v2-b332480e/confirmation.csv) · [29/32](../runs/20261209T012226Z-stability-v2-372a0b37/confirmation.csv)

## Đối chiếu bốn run gần nhất

Các run đều dùng i5-12500H, 16 vCPU 0–15, WSL2 kernel 6.18.58.1, GCC 15.2.0, libgomp cùng hash bắt đầu 645478cbe100d146, cờ -O3 -march=native -std=gnu11 -fopenmp, dữ liệu seed 2026, OMP_PLACES=threads, dynamic FALSE và thread limit 16. Mỗi run có 224 lượt survey ×5 rep và 64 lượt confirmation ×10 rep, tổng 288 lượt cấu hình, 1.760 rep. Cả bốn có đủ bản ghi được chấp nhận, đúng output/team theo kiểm tra driver và không major fault hoặc thay đổi bộ đếm swap.

Mỗi block confirmation có 32 cấu hình duy nhất, 10 rep và hai warm-up. Seed thứ tự là 2026120921/2026120922 trong cả bốn run; seed survey là 2026120911/2026120912. Hai block trong một run có thứ tự xáo trộn khác nhau. Việc lặp lại cùng seed giữa các run hạn chế cách diễn giải tính độc lập của các lần xác nhận. Tỷ lệ đạt là mô tả dữ liệu đã quan sát, chưa là ước lượng xác suất đạt ở một phiên tương lai.

| Run rút gọn | p=4 | p=12 | p=14 | p=16 |
|---|---:|---:|---:|---:|
| 011636, PASSIVE/close | 3/8 | 6/8 | 5/8 | 7/8 |
| 012017, PASSIVE/spread | 6/8 | 6/8 | 7/8 | 8/8 |
| 012048, ACTIVE/close | 5/8 | 6/8 | 7/8 | 4/8 |
| 012226, PASSIVE/spread | 7/8 | 6/8 | 8/8 | 8/8 |
| Hai phiên PASSIVE/spread cộng lại | 13/16 | 12/16 | 15/16 | 16/16 |

PASSIVE/spread đạt **56/64 = 87,5%**, với p=16 đạt **16/16**. Hai phiên này là hai phiên gần nhất có cùng policy PASSIVE/spread; giữa chúng có một phiên ACTIVE/close. Tổng 64 gồm 32 cấu hình được đo hai lần. Trong 8 lần đối chiếu trượt, Blocked n=2^16 p=12 và Blocked-opt n=2^20 p=4 mỗi cấu hình xuất hiện hai lần. Bốn điểm còn lại là Blocked n=2^16 p=14, Blocked n=2^20 p=4, Blelloch n=2^20 p=12 và Blocked-opt n=2^20 p=12.

### Blocked-opt n=2^20, p=4

| Run | Median block 1 / block 2 (µs) | Gap |
|---|---:|---:|
| 011636 | 1.130,28 / 577,19 | 95,82% |
| 012017 | 708,19 / 560,17 | 26,42% |
| 012048 | 165,76 / 267,50 | 61,38% |
| 012226 | 557,99 / 1.527,14 | 173,69% |

Điểm này trượt cả bốn lần dưới ba lựa chọn wait/bind. Số đo không hỗ trợ kết luận vấn đề chỉ xuất hiện ở p=16, hoặc chọn p=4 là đủ loại nhiễu. Các dữ liệu hiện có chưa phân biệt được tác động lập lịch host/guest, cache, tần số hay tải nền tới từng rep.

## Tải host và điều kiện đo

Thời điểm trong bảng là cửa sổ telemetry Windows, UTC+7 ngày 09/12. Tỷ lệ CPU host gồm benchmark. Các snapshot power cho AC Online, pin 80%, plan Turbo cùng GUID 6fecc5ae-f350-48a5-b669-b472cb895ccf ở cả bốn phiên.

| Run | Cửa sổ host | CPU Windows min / median / max | Loadavg guest 1 phút đầu → cuối | RAM khả dụng thấp nhất | RSS cao nhất |
|---|---|---:|---:|---:|---:|
| 011636 | 08:16:44–08:17:02 | 3,3 / 32,8 / 80,7% | 0,07 → 0,63 | 6,85 GiB | 28.572 KiB |
| 012017 | 08:20:25–08:20:43 | 3,4 / 44,0 / 81,3% | 0,19 → 0,69 | 6,90 GiB | 28.600 KiB |
| 012048 | 08:20:57–08:21:15 | 1,4 / 38,9 / 79,3% | 0,66 → 1,87 | 6,89 GiB | 28.632 KiB |
| 012226 | 08:22:33–08:22:51 | 3,9 / 26,9 / 86,6% | 0,67 → 1,96 | 6,90 GiB | 28.532 KiB |

Quota cgroup root và /non-systemd đều max 100000; effective cpuset 0–15, nr_throttled và throttled_usec bằng 0 trước/sau. Không có biến OMP_*/GOMP_* thừa kế trong các snapshot. Child nhận policy từ manifest. dllhost tích lũy khoảng 3,69–4,11 s CPU giữa hai snapshot của từng run; các tiến trình nền khác và sampler cũng có hoạt động. Không có chuỗi xung/nhiệt độ đủ tin cậy để phân tích từng rep. CPU host trung vị thấp hơn ở phiên 29/32 chỉ là quan sát đồng thời.

Sampler Windows dùng 0,438–0,500 s CPU mỗi phiên; sampler guest dùng khoảng 0,011–0,014 s CPU. Chi phí này chưa được tách bằng A/B và được tính như một điều kiện đo. [Host 011636](../runs/20261209T011636Z-stability-v2-2a53f95a/windows-environment.json) · [Host 012017](../runs/20261209T012017Z-stability-v2-080bbcf1/windows-environment.json) · [Host 012048](../runs/20261209T012048Z-stability-v2-b332480e/windows-environment.json) · [Host 012226](../runs/20261209T012226Z-stability-v2-372a0b37/windows-environment.json)

## Đánh đổi tốc độ và độ lặp lại

Ở survey của run 012017, n=2^16 p=4, median hai block của baseline wait mặc định/false so với PASSIVE/spread là:

| Kernel | Baseline (µs) | PASSIVE/spread (µs) | Tỷ lệ thời gian cùng block |
|---|---:|---:|---:|
| Copy | 3,07 / 3,17 | 58,05 / 68,87 | 18,9× / 21,7× |
| Blocked | 10,75 / 6,59 | 120,29 / 126,98 | 11,2× / 19,3× |
| Blocked-opt | 14,56 / 11,76 | 111,94 / 105,51 | 7,7× / 9,0× |
| Blelloch | 36,53 / 35,53 | 1.136,54 / 1.366,11 | 31,1× / 38,4× |

Wait và bind thay đổi đồng thời trong bảng này, thời điểm đo cũng khác. Đây là chi phí quan sát được của điều kiện thực thi, chưa cô lập tác động riêng của PASSIVE. Survey bốn run gần nhất cho PASSIVE/spread đạt 9/16, 12/16, 10/16, 13/16; baseline lần lượt 5/16, 12/16, 8/16, 9/16. Kết quả hỗ trợ chọn PASSIVE/spread làm điều kiện cố định cho nghiên cứu độ biến động, đồng thời yêu cầu báo rõ chi phí trên workload nhỏ. [Survey cặp 012017](../runs/20261209T012017Z-stability-v2-080bbcf1/survey-pairs.csv)

Nhóm n=2^23 và 2^26 chưa chạy trong các phiên này vì điều kiện dừng của giao thức cũ. Chưa có bằng chứng để khái quát tỷ lệ ổn định sang vùng vượt cache. Đề xuất thay mục tiêu nghiên cứu và quy tắc diễn giải được trình bày trong V3; lịch sử NO-GO vẫn áp dụng cho giao thức trước.
