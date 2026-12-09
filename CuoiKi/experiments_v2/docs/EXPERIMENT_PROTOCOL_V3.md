# Giao thức V3 chính thức — phê duyệt phương án B

Phê duyệt ngày 09/12/2026 theo yêu cầu người dùng. Đây là giao thức nghiên cứu hiệu năng và độ biến động trên WSL2. Không thay đổi thuật toán, chương 1–4, ma trận/gate V1/V2 hoặc các hồ sơ NO-GO cũ. Không nhập rep từ run khác.

## Điều kiện cố định

GCC 15.2.0; `-O3 -march=native -std=gnu11 -fopenmp`, các warning/include/linker flags trong Makefile hiện có; int64; seed dữ liệu 2026. `OMP_WAIT_POLICY=PASSIVE`, `OMP_PROC_BIND=spread`, `OMP_PLACES=threads`, `OMP_DYNAMIC=FALSE`, thread limit 16, max active levels 1, worker stack 8M. TN09 giữ false/close/spread và affinity probe, wait luôn PASSIVE. Child loại ambient OMP/GOMP/LD rồi đặt môi trường hiệu lực. Không đổi host power plan.

Mỗi Run ID lưu snapshot nguồn, hash nguồn/compiler/libgomp/binary, compiler flags, guest kernel/CPU/cpuset/cgroup, ambient và effective environment, power plan/AC, telemetry guest và Windows cùng chi phí sampler. Thay môi trường cố định hoặc nguồn tạo Run ID mới. Tải nền và telemetry là điều kiện quan sát, không dùng để chọn rep.

## Ma trận và lịch

CSV V3 có 1.438 yêu cầu logic, 1.086 nguồn độc lập và 352 alias, namespace `V3-`. Giữ tọa độ n/p/B/retention V1. Khóa thực thi gồm kernel thực (v0→blocked, no_double_buffer→v4), kind, n, p, B có ý nghĩa, wait/bind/places, affinity probe, retention, seed/input/predicate, timing scope, binary trong cùng Run ID và block. Kiểm tra toàn bộ ánh xạ; TN09/spread giữ nguồn riêng vì probe.

Phạm vi khóa trước block 1: required 869; extension-no-tn06 202; tn06 15; combined 1.071; all 1.086 khi TN06 đủ gate. Không hỗ trợ append extension vào cùng Run ID. Chạy extension sau required tạo Run ID khác, lịch riêng; không gọi đó là lịch all và không dùng baseline Run ID khác.

Hai hoán vị độc lập seed 2026121001/2026121002 được lưu trước đo. Chạy toàn bộ block 1 trước block 2. Mỗi cấu hình/block là process mới: setup/first-touch ngoài timer, hai warm-up và 10 rep. Tổng 20 rep, bốn warm-up mỗi nguồn. Warm-up thứ nhất quan sát team; xác minh đầu ra ngoài timer; compiler scratch của omp_scan vẫn trong timer theo nhãn scope.

Raw key `(run_id, environment_id, measure_id, block_id, rep_in_block)` với rep 0–9. `attempt_id` riêng, timestamp UTC và stdout/stderr mọi attempt. Chỉ attempt hoàn chỉnh đầu tiên qua guard được chấp nhận. Không đo lại block đã chấp nhận; không ghép rep giữa attempt. Resume giữ lịch, chỉ thực hiện đơn vị thiếu; interruption giết process con và giữ hồ sơ. Tối đa một retry cho interruption/timeout/paging/infrastructure; hoãn RAM trước cấp phát không tiêu retry. Không tự retry trong một phiên; người vận hành xử lý nguyên nhân rồi resume. Sai correctness/team/provenance chặn tiếp; không retry theo tốc độ/CV/Gap.

## Guard nghiêm ngặt

Chạy hai suite TN01 từ fresh build trước đo. Team thực đúng p, output/count/thứ tự đúng theo benchmark, đủ 10 rep duy nhất dương hữu hạn. RAM: 16n cho scan thông thường; 24n cho Hillis–Steele/omp_scan; 16n+8next_pow2(n) cho Blelloch; 32n cho Par3; cộng dự phòng 768 MiB và xét cgroup memory.max/high. Trần n=2^27. Không major fault trong rep hoặc thay đổi pswpin/pswpout giữa trước/sau process. Minor faults chỉ ghi chẩn đoán. Timeout 1.200 giây gồm setup/xác minh. Rep/log không đạt giữ cách ly, không tổng hợp chính thức.

## Phân tích đã khóa

Áp dụng đầy đủ [UNCERTAINTY_ANALYSIS_PLAN.md](UNCERTAINTY_ANALYSIS_PLAN.md), bao gồm các quy tắc TN01–TN10 và giới hạn diễn giải. Median per-block; pooled median tính trực tiếp 20 rep; mean/min/max, quartile inclusive, IQR, SD mẫu, CV từng block và pooled. Gap=max(M1,M2)/min(M1,M2)−1; signed drift=M2/M1−1. Gap>25% và CV>20% là cờ chất lượng, không loại dữ liệu, không lý do retry. Không lọc outlier. Hai block không đủ suy luận nhiều máy/ngày hoặc CI/p-value từ 20 rep như 20 phiên độc lập.

Chỉ gọi A nhanh hơn B nhất quán khi cả hai đủ block, Gap≤25%, CV mỗi block≤20%, A có median thấp hơn cả hai block, max median A < min median B và IQR A hoàn toàn dưới B trong từng block. Khác trường hợp đó báo chưa phân định chắc chắn thứ hạng. Speedup/efficiency/throughput dùng baseline tương thích cùng Run ID/block/n/policy/input/scope; thiếu baseline để thiếu có lý do. TN04 dùng baseline cùng per-thread workload; TN03 báo Seq và self p=1. Hiệu dụng 16n/T không phải DRAM bandwidth đo thực. Alias tham chiếu nguồn, không tăng số mẫu độc lập. Thiếu một block vẫn báo block còn lại; không có pooled/Gap. Coverage tách logical/independent/measure-block và nguồn ngoài phạm vi. Biểu đồ hai median/IQR, đánh dấu Gap cao.

## Xác nhận workload lớn và TN06

Sau runner verification, đúng một nhóm Copy/Blocked/Blocked-opt/Blelloch × n=2^23,2^26 × p=4,12,14,16. Seed 2026121011/2026121012; 32 nguồn, 64 process, 640 rep, 128 warm-up. Gate kỹ thuật không yêu cầu 32/32 Gap. Không chạy lại để cải thiện Gap/CV. Cập nhật dự toán từ elapsed thực, tách ngoại suy và vùng chưa xác nhận n=2^27/Par3.

TN06 calibration: V5 và instrumented tại n=2^20, B=32768, p=4/16; block 1 A–B, block 2 B–A trong mỗi p; 10 rep và hai warm-up/lượt, 80 rep và 16 warm-up. H[b]=median instrumented/median V5−1. Chỉ nghiệm thu định lượng tại phạm vi kiểm chứng nếu cả hai Gap≤25%, mọi block CV≤20%, cả H không âm và |H1−H2|≤0,10. Không đạt: chưa phân giải overhead, TN06 chưa nghiệm thu, không chặn combined. Không trừ overhead trung bình khỏi pha, không suy rộng sang 15 điểm TN06. Gate all/TN06 vẫn khóa khi chưa đủ bằng chứng cho toàn phạm vi.

## Niêm phong và thực thi

Entry point riêng `scripts/v3.py`; SHA-256 CSV/protocol ở `protocol/v3-lock.json`. Snapshot manifest có seal, source/binary hashes; verify tái tính thống kê và đối chiếu raw exports. Gate V3 nhận đúng schema 3 và nhóm large hợp lệ, cùng môi trường; không dùng V1/V2 NO-GO như bằng chứng PASS. Không tự động Full: người dùng chạy lệnh bàn giao sau nghiệm thu.
