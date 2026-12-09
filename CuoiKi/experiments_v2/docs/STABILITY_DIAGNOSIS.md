# Chẩn đoán nhiễu trong WSL2

## Ba hiện tượng

1. **Blocked-opt, n=2^20, p=16.** Median false/close/spread của Pilot là 15.995/148/134 µs. Full cũ cho 15.825/4.721/145 µs ở cùng điều kiện. Binding có thể tạo chênh lệch lớn trong các lượt đo này, nhưng close thay đổi hơn 30 lần giữa hai run. Không đủ căn cứ chọn policy nhanh nhất để làm mặc định.
2. **V4 và no_double_buffer.** Snapshot đăng ký cả hai nhãn với `tiled_v4`. Pilot cho 23,95/8,21 ms ở p=16, Full cũ cho 144,65/142,44 µs. Chênh lệch Pilot giữa hai lần đo cùng mã là bằng chứng về độ lặp lại thấp. Ma trận khóa đo kernel này một lần mỗi điều kiện rồi ánh xạ hai nhãn.
3. **Cụm gần 8 và 16 ms.** Full cũ có 116 rep trong khoảng 8 ms ±0,15 ms và 100 rep trong khoảng 16 ms ±0,15 ms, tính trên toàn lưới. Preflight hiện tại có 13 và 4 rep trong hai cửa sổ đó. Một số cấu hình nhỏ chuyển từ chục µs sang nhiều ms giữa hai block. Các cửa sổ mô tả dữ liệu, chưa định danh chu kỳ lập lịch hay nguyên nhân phần cứng.

[Full cũ](LEGACY_FULL_ANALYSIS.md) · [Pilot](PILOT_FINDINGS.md) · [Kết quả hai block](../runs/20261208T235406Z-validation-dd500069/stability.csv)

## Kiểm tra môi trường

| Kiểm tra | Bằng chứng và giới hạn |
|---|---|
| CPU quota/throttling | `cpu.max=max 100000` tại `/non-systemd` và root. `nr_throttled=0` và `throttled_usec=0` trong snapshot trước/sau. Có thể loại dấu hiệu throttling do quota cgroup đã đọc trong lượt này. |
| WSL2 | WSL 3.0.5.0, 16 vCPU khả dụng, root effective cpuset 0–15. Không tìm thấy `.wslconfig` tại user profile kiểm tra. `lscpu` báo 8 core/2 thread mỗi core từ guest. |
| Context switch/migration | Runner lưu voluntary/involuntary context switch của cả tiến trình con qua `getrusage(RUSAGE_CHILDREN)`, gồm warm-up và khâu ngoài vùng đo. Không có chuỗi context switch trong từng rep hay số migration đáng tin. Không có `perf`, PMU guest chỉ mở được software task-clock theo probe. |
| Tải nền WSL2 | Loadavg trước đo 0,18/0,06/0,02 và sau block 2 là 0,36/0,10/0,03. CPU PSI `some avg10` 0,15% lúc đầu và 0,29% sau block 2. Snapshot liệt kê các tiến trình nền hệ thống. Chưa quan sát liên tục ở độ phân giải từng rep. |
| Tải nền Windows | Một ảnh chụp CIM sau phần đo, trong lúc validation còn chạy, ghi CPU tổng 36%. Các tiến trình đứng đầu lúc đó gồm vmmemWSL, Chrome và System. Chỉ số từng tiến trình có thang cộng qua CPU và có thể vượt 100%. Mẫu này chưa xác nhận tải tại thời điểm xảy ra các đỉnh. |
| Nhiệt độ và xung | Chưa đo được theo từng lượt benchmark. Guest không có thermal zone hoặc cpufreq policy quan sát được, hwmon AC1/BAT1 cung cấp nguồn điện/pin. Windows trả một snapshot tổng sau lượt đo với `ProcessorFrequency=2500` và `PercentProcessorPerformance=132`. Snapshot không đồng bộ với benchmark và không xác định xung từng luồng. Truy vấn ACPI không trả số đo nhiệt độ. |
| libgomp | Gói guest `libgomp1 16-20260322-1ubuntu1`, GCC build 15.2.0. SHA-256 thư viện bắt đầu `645478cbe100d146` và trùng Pilot/Full cũ. |

[Snapshot môi trường](../runs/20261208T235406Z-validation-dd500069/environment.json) · [Telemetry sau block 2](../runs/20261208T235406Z-validation-dd500069/stability-2/outcome.json)

## Lưới chẩn đoán wait/binding

Blocked-opt n=2^20, p=16, B=32.768, `OMP_PLACES=threads`. Mỗi cặp có 10 rep, hai warm-up. Median tính bằng ms. Bộ kiểm tra affinity xác nhận mask trong guest.

| Wait | false | close | spread | Context switch tự nguyện / không tự nguyện |
|---|---:|---:|---:|---|
| ACTIVE | 6,350 | 2,075 | 0,405 | false 8/26, close 23/11, spread 23/8 |
| PASSIVE | 1,654 | 2,001 | 1,692 | false 772/0, close 786/0, spread 775/0 |

ACTIVE/false có max 8,05 ms và nhiều switch không tự nguyện hơn ở lượt này. PASSIVE cho median giữa các bind gần nhau hơn trong lưới nhỏ, với nhiều switch tự nguyện hơn. Một lượt cho mỗi policy còn lẫn ảnh hưởng thứ tự và tải. Chưa đủ bằng chứng để quy nguyên nhân cho scheduler, quota, P-core/E-core, nhiệt độ hoặc băng thông bộ nhớ. Policy nền vẫn là mặc định của runtime. Nếu cần thử PASSIVE hoặc binding mới trên lưới lớn, khóa thành phiên bản riêng theo độ ổn định và chạy hai block độc lập dưới cùng tiêu chí. [Raw chẩn đoán wait/binding](../runs/20261208T235406Z-validation-dd500069/wait_binding.csv)
