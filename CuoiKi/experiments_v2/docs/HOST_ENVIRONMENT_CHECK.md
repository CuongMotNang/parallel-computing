# Môi trường đo và chi phí telemetry

Run `20261209T004217Z-stability-v2-a0f6d96c`, ngày 09/12/2026. Mẫu Windows được ghi khoảng 07:42:32–07:42:59 (UTC+7), bao quanh lượt khảo sát và xác nhận. Các mốc block có trong manifest và outcome từng thư mục con.

| Hạng mục | Quan sát |
|---|---|
| Nguồn và power plan | Windows báo đang cắm AC (`Online`), pin 80%, plan đang hoạt động là Turbo, GUID `6fecc5ae-f350-48a5-b669-b472cb895ccf`. Kiểm tra ở đầu phiên. |
| Tải Windows | 36 khoảng lấy mẫu từ `GetSystemTimes`. CPU tổng min/median/max **17,0% / 55,4% / 92,8%**. Khoảng đầu/cuối là **24,9% / 17,0%**. Các mẫu trong phiên gồm cả tải do benchmark. |
| Tiến trình nền Windows | Chênh CPU time trước/sau lớn nhất gồm ba tiến trình Chrome (+23,41/+13,73/+10,28 s), dllhost (+5,69 s), Code (+4,31/+2,67/+2,09 s) và audiodg (+1,77 s). Đây là chênh theo PID tồn tại cả hai đầu, không quy được CPU time vào từng rep. |
| Tải WSL2 | 53 khoảng mẫu từ `/proc/stat`, CPU tổng min/median/max **0,0% / 15,2% / 98,7%**. Khoảng đầu/cuối 0,1% và 0,0%. Snapshot tiến trình ghi systemd, udev-worker, networkd-dispatcher, snapd và Python. Tỷ lệ từ `ps` phản ánh thời gian sống tiến trình. |
| vCPU, quota, cpuset | 16 vCPU 0–15. Effective cpuset của root 0–15. `cpu.max=max 100000` ở root và `/non-systemd`. `nr_throttled=0`, `throttled_usec=0` ở đầu/cuối. |
| RAM, swap, paging | 288 lượt cấu hình được chấp nhận. RAM khả dụng **6,90–7,02 GiB** trước/sau, peak RSS **28.616 KiB**. 0 major fault và 582 minor fault. Bộ đếm swap-in/out bằng 0. |
| GCC/libgomp | GCC 15.2.0 và cờ `-O3 -march=native -std=gnu11 -fopenmp`. Gói libgomp1 `16-20260322-1ubuntu1`; SHA-256 runtime bắt đầu `645478cbe100d146`. |
| Nhiệt độ/xung | Guest không xuất thermal zone hoặc cpufreq policy đọc được. Máy Windows không cung cấp chuỗi nhiệt độ hoặc xung đủ tin cậy gắn với từng block của lượt đo này. |

## Biến OpenMP và chi phí bộ lấy mẫu

Không có biến `OMP_*` hoặc `GOMP_*` thừa kế trong tiến trình điều phối. Runner làm sạch hai nhóm biến, kể cả `GOMP_SPINCOUNT`, `GOMP_CPU_AFFINITY`, `OMP_WAIT_POLICY`, `OMP_PROC_BIND`, `OMP_PLACES`, `OMP_DYNAMIC` và `OMP_THREAD_LIMIT`. Driver đặt dynamic FALSE, thread limit 16, số luồng theo cấu hình, max active levels 1, stack 8M và places threads. Lượt theo baseline để wait unset. Sáu policy khảo sát đặt wait và bind tường minh, spin count để runtime quyết định. Nếu người dùng đặt các biến đó trong shell, child benchmark nhận các giá trị từ giao thức.

- **Windows:** đọc khoảng mỗi 750 ms. Median wall của phép đọc 414 µs, max 10,25 ms. Toàn tiến trình lấy mẫu dùng 0,75 s CPU, gồm startup và snapshot tiến trình. Tỷ lệ xấp xỉ 2,7% của một luồng nếu quy trên cửa sổ ghi 27,4 s.
- **WSL2:** 54 mẫu, cách nhau khoảng 500 ms. Median đọc và ghi 1,96 ms, max 15,69 ms. Luồng lấy mẫu dùng 0,049 s CPU, xấp xỉ 0,18% của một luồng trên cùng cửa sổ.
- Các con số đo chi phí của sampler. Ảnh hưởng lên từng kernel chưa được xác định bằng thí nghiệm A/B. Cùng cách lấy mẫu được dùng ở cả hai block, nên telemetry vẫn là một điều kiện cần ghi khi diễn giải kết quả.

Phiên kiểm tra chỉ đọc trạng thái host. Không có thao tác đóng ứng dụng, chỉnh power plan, đổi cấu hình hoặc khởi động lại WSL2 trong lúc nghiệm thu. Mức CPU Windows và các tiến trình nền là bằng chứng có tải cạnh tranh trong cửa sổ đo, chưa xác định được nguyên nhân riêng của các rep chậm.

[Manifest](../runs/20261209T004217Z-stability-v2-a0f6d96c/manifest.json) · [Windows load](../runs/20261209T004217Z-stability-v2-a0f6d96c/windows-load.csv) · [Snapshot Windows](../runs/20261209T004217Z-stability-v2-a0f6d96c/windows-environment.json) · [WSL load](../runs/20261209T004217Z-stability-v2-a0f6d96c/guest-load.jsonl) · [Chi phí telemetry](../runs/20261209T004217Z-stability-v2-a0f6d96c/telemetry-overhead.json)
