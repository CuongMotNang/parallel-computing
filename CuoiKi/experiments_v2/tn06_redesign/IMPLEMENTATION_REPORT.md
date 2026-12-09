# Prototype và kết quả kiểm tra kỹ thuật

Prototype có năm chế độ trong cùng binary, driver chung và một worker đo mẫu cho M2/M3/M4. M0/M1 lấy hàm từ snapshot Combined và kiểm tra hash trước build. Việc đổi đích đồng hồ qua con trỏ ở M2/M4 giữ cùng mã worker. Thư mục `src/` chứa driver, worker, đồng hồ giả và probe clock. `scripts/study.py` tạo ma trận, build, kiểm tra kỹ thuật và điều khiển pilot. `scripts/assess.py` tính các ngưỡng từ log pilot. Bộ hỗ trợ V3 chỉ được đọc và đối chiếu với hash snapshot. [Mã worker](src/profile.c) · [Bộ đánh giá](scripts/assess.py).

| Kiểm tra kỹ thuật | Kết quả |
|---|---|
| Correctness M0–M4 | 20/20 process qua. Mỗi phương pháp có bốn ca `(n,p,B)` gồm `(1,1,1)`, `(33,4,3)`, `(4099,4,128)`, `(131089,16,1024)`. Sau mỗi lời gọi, so từng phần tử và canary cuối vùng. Mỗi process có 2 warm-up và 2 rep |
| Team, affinity, tài nguyên và bản ghi | Đúng team và mặt nạ guest khi warm-up, đủ khóa timer và đúng parity. Không major fault trong vùng rep hoặc thay đổi swap counters ở các ca kỹ thuật |
| Reproducible build | Hai build độc lập cho cùng SHA-256 của benchmark và timer probe. GCC 15.2.0, flags tối ưu V3, warning nghiêm ngặt, không LTO |
| Đối chứng mã máy | Disassembly có một `sampled_scan._omp_fn.0`, với lời gọi gián tiếp đến reader. V5/M1 link từ nguồn niêm phong. Toàn binary có layout và driver mới, nên SHA-256 của binary khác Combined |
| Kiểm tra bộ đánh giá | Fixture giả lập cho kết quả GO có phạm vi, từ chối stdout bị sửa và NO-GO khi H âm. Fixture không dùng số đo thực |

Kết quả dùng bằng chứng build cuối. Các thư mục `technical-*` trước đó ghi lại các bước phát triển. [Kiểm tra cuối](evidence/technical-20261209T033438Z-be61ab/checks.json) · [Build](evidence/technical-20261209T033438Z-be61ab/build-a/build.json) · [Disassembly](evidence/technical-20261209T033438Z-be61ab/probe-assembly.txt) · [Fixture](evidence/assessor-smoke.log).

| Probe timer kỹ thuật | Số delta | Tick danh nghĩa | Median delta | P99 delta |
|---|---:|---:|---:|---:|
| p=4 | 49.152 | 1 ns | 22 ns | 24 ns |
| p=16 | 196.608 | 1 ns | 25 ns | 60 ns |

Hai lần đọc liên tiếp được đo trên cùng thread. Giá trị P99 là mốc thực nghiệm về độ phân giải, gồm khoảng cách giữa hai lần đọc và nhiễu khi chạy probe. Nó không xác định toàn bộ chi phí instrumentation trong kernel. Pilot sẽ đo lại mốc này trong từng phiên và kiểm tra trực tiếp wall-time M0–M4. [Raw và tóm tắt timer](evidence/technical-20261209T033438Z-be61ab/timer/summary.json).

Các ca nhỏ xác minh phép tính, cơ chế ghi mẫu và runner. Bằng chứng về mức can thiệp 5% và tính nhất quán pha vẫn cần pilot theo thiết kế được duyệt. Trạng thái hiện tại là chờ duyệt pilot. [Kế hoạch](EXECUTION_PLAN.md).

Đối chiếu danh sách file và SHA-256 của Combined với inventory đã tạo trong lần review trước cho kết quả trùng 8.635/8.635 file. [Biên nhận](evidence/combined-sha256-verification.json).
