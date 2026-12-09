# Nguyên nhân và giới hạn của phép đo TN06

Hai lần hiệu chỉnh cho thấy overhead của M1 chưa tách được khỏi biến động khi chạy. Cùng binary GCC 15.2.0, p=16 chuyển từ H âm ở cả hai block sang khoảng +7,3% ở cả hai block. Ở p=4, phiên xác nhận có H +38,27% rồi −4,86% dù median V5 giữa hai block chỉ lệch 1,22%. Bản instrumented lệch 43,59%, với CV lên 69,56%. Cả hai phiên đủ dữ liệu kỹ thuật. [Hồ sơ hiệu chỉnh và xác nhận](../tn06_reviews/20261209T031518Z/TN06_FOLLOWUP_REPORT.md).

Trong rep 4 của block 2 ở p=4, M1 mất 1,958 ms. Chín rep còn lại nằm trong 0,468–0,622 ms. Tổng khoảng barrier trên bốn thread trong rep đó là 6,597 ms, còn chín rep kia trong 1,020–1,406 ms. Đột biến xuất hiện đồng thời ở các khoảng bao quanh barrier. Chỉ số này không cho biết thread nào đến muộn vì preemption, mất cache hay mất cân bằng công việc. Rep được giữ nguyên. [Dữ liệu pha của phiên xác nhận](../tn06_reviews/20261209T031518Z/phase-diagnostics.csv).

## Vị trí và số lần đọc đồng hồ

| Vị trí M1 | Đo cái gì | Can thiệp có thể xảy ra |
|---|---|---|
| Sau khi vào parallel region và trước khi ghi kết quả thread | Hai đầu của elapsed thread | Thêm công trước tile đầu và trước cuối vùng song song |
| Đầu tile trước tính đoạn con | Mốc reduce | Đọc timer trong vòng lặp |
| Sau ghi tổng cục bộ và ngay trước barrier | Mốc arrive | Dời thời điểm thread đến barrier |
| Ngay sau barrier | Mốc leave | Dời thời điểm thread đọc các tổng của tile |
| Sau vòng offset trước vòng scan | Mốc scan start | Khoảng offset còn chứa cập nhật hai bộ đếm reduce/barrier |
| Sau scan trước đổi buffer | Mốc scan end | Ghi bộ đếm và kéo dài khoảng tới tile tiếp theo |

M1 gọi (5\lceil n/(Bp)\rceil+2) lần mỗi thread mỗi rep, ngoài hai lần đọc wall-time ở driver. Ở n=2²⁰, B=32768 có 42 lần mỗi thread với p=4 và 12 với p=16. Probe cũ ước lượng khoảng 1,024 µs/thread và 0,346 µs/thread. Các con số đó đo lời gọi nối tiếp trong probe. Chi phí trong kernel còn phụ thuộc cách biên dịch và tương tác đồng bộ. [Mẫu nguồn](../src/tiled.inc) · [Probe cũ](../tn06_reviews/20261209T031518Z/timer-summary.json).

## Bằng chứng từ compiler và bộ nhớ

V5 và M1 cùng bật tiling, padded slots, SIMD reduction, private offsets và double buffer. Cả hai có một barrier trong vòng tile ở mức source. M1 thêm timestamps, phép tính double và bản ghi per-thread. Input, output và bố trí scratch của thuật toán giữ cùng công thức. [Khai triển macro](../src/kernels.c) · [Mẫu nguồn](../src/tiled.inc).

Assembly hai worker đều có `vpaddq` trên YMM để giảm tổng đoạn con. Vòng inclusive scan vẫn có chuỗi cộng phụ thuộc accumulator và store đầu ra. GCC thay đổi control flow, register và cách truy cập stack quanh các mốc đo. Thống kê tĩnh của build cũ ghi 404/432 instruction và 60/87 tham chiếu stack V5/M1. Call site barrier tĩnh 2/1 phản ánh mã đã sinh, không cho phép đếm số barrier động. M1 giữ giá trị thời gian qua các lời gọi, dùng thêm phép tính floating point và ghi phase. Việc đó thay đổi liveness và lưu lượng bộ nhớ mà worker tạo ra. Số tham chiếu stack gồm cả local và spill, chưa đo được mức spill hoặc cache miss khi chạy. [Worker V5](../tn06_reviews/20261209T031518Z/tiled_v5._omp_fn.0.asm) · [Worker M1](../tn06_reviews/20261209T031518Z/scan_profile._omp_fn.0.asm) · [Chẩn đoán vectorization](../runs/20261209T031708Z-v3-profiling-19392f6c/bin/vectorization.log).

## Runtime và host

Biến động của khoảng barrier là quan sát trực tiếp. PASSIVE cho phép worker đợi thụ động theo libgomp, nên thời điểm tới/rời barrier có thể nhạy với lịch guest và host. Spread/threads xác định affinity guest, chưa xác định vị trí P/E-core trên host. Hai phiên không có dấu hiệu paging hoặc CPU quota throttling. Mức CPU Windows median giảm từ khoảng 15,3% xuống 9,5% trong khi p=4 vẫn trượt. Sampler đủ để ghi bối cảnh, nhưng khó gắn một điểm tải host với rep dưới vài mili giây. Hardware cycles, instructions và cache misses không khả dụng trong PMU probe. Preemption, đổi xung và cache vẫn là giả thuyết, chưa có trace đủ để chọn một nguyên nhân. [Telemetry](../tn06_reviews/20261209T031518Z/telemetry-comparison.json) · [PMU](../tn06_reviews/20261209T031518Z/pmu-probe.log).

Khác biệt codegen có bằng chứng tĩnh, thời gian đồng bộ có bằng chứng quan sát từ M1, còn chi phí riêng của việc đọc clock có probe ngoài kernel. Đối chứng M4 sẽ đo bằng cùng worker của M2 để giảm nhiễu codegen khi đổi đích lời gọi. M0 giữ baseline V5 trong cùng binary và cùng driver để đo mức can thiệp tổng thể. Thiết kế xáo trộn và đảo thứ tự dựa trên nguy cơ sai lệch do setup đã được mô tả trong nghiên cứu đo hiệu năng. [Mytkowicz et al., ASPLOS 2009](https://doi.org/10.1145/1508244.1508275).
