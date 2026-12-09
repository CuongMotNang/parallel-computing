# Đề xuất giao thức V3 cho hiệu năng và độ biến động

**Trạng thái đề xuất, chờ phê duyệt.** V3 đặt câu hỏi hiệu năng và mức lặp lại của các kernel OpenMP trong điều kiện WSL2 được ghi nhận. Việc chấp nhận thu thập dữ liệu dựa trên tính đúng và tính toàn vẹn. Gap 25% là chỉ báo mức chắc chắn của diễn giải. Các hồ sơ NO-GO V1/V2 giữ nguyên giá trị đối với tiêu chí 32/32 trước đây.

## Điều kiện thực thi đề xuất

- Cố định OMP_WAIT_POLICY=PASSIVE, OMP_PROC_BIND=spread và OMP_PLACES=threads cho phần nền. Giữ OMP_DYNAMIC=FALSE, OMP_THREAD_LIMIT=16, OMP_MAX_ACTIVE_LEVELS=1, stack worker 8M. GOMP_SPINCOUNT và GOMP_CPU_AFFINITY được bỏ khỏi môi trường child để libgomp xử lý theo giao thức. Ghi ambient lẫn effective environment.
- TN09 dùng đủ false/close/spread, cố định wait PASSIVE. Policy nền được chọn vì bằng chứng lặp lại trong hai phiên cùng policy, thay vì tốc độ nhanh nhất. Tất cả kết luận hiệu năng gắn với chế độ PASSIVE/spread này; phép so workload nhỏ phải nêu chi phí chờ/đồng bộ quan sát được.
- GCC 15.2.0, -O3 -march=native -std=gnu11 -fopenmp, int64, seed dữ liệu 2026. Ghi hash nguồn, nhị phân, libgomp, compiler, kernel, host, power plan, trạng thái AC/pin, vCPU/cpuset và cgroup. Một Run ID giữ nguyên các điều kiện này. Các seed chỉ điều khiển lịch, dữ liệu cùng tọa độ giữ nguyên.
- Một benchmark tại một thời điểm. Telemetry lấy mẫu như phiên đã đo, ghi thời gian và chi phí sampler. Tải nền được lưu để giải thích độ bất định. Không dùng tải hoặc thời gian nhanh/chậm để chọn rep sau khi quan sát. Không điều khiển phần mềm hay power plan ngoài phạm vi được cho phép.

## Lưới TN01–TN10 và alias

Giữ các tọa độ n/p/B/retention và câu hỏi TN01–TN10. Ma trận mục tiêu vẫn **1.438 yêu cầu logic, 1.086 phép đo nguồn, 352 alias**, gồm 869 required và 217 extension. Trong 217 extension có 15 TN06, 165 điểm B mới và 37 điểm n=2^27. TN06 có điều kiện nghiệm thu riêng.

Chuyển bind nền từ false sang spread trên mọi yêu cầu ngoài TN09, giữ nguyên ba bind TN09 và thêm wait policy vào khóa thực thi. Khóa tái sử dụng mới gồm kernel thực, n, p, B có ý nghĩa, wait, bind, places, probe affinity, dữ liệu/seed/predicate, timing scope, nhị phân và block. V0 tiếp tục trỏ hàm Blocked; no_double_buffer trỏ V4. Per-thread workload của TN04 là nhãn phân tích từ n/p.

Đề xuất vẫn giữ hàng TN09/spread độc lập với scan nền spread vì TN09 có chế độ quan sát affinity riêng và yêu cầu log policy. Với quy tắc này số nguồn/alias dự kiến được bảo toàn. Trước triển khai phải kiểm tra toàn bộ 1.438 ánh xạ bằng khóa mới, không chỉ đổi nhãn metadata. Mỗi alias cùng block lấy đúng 10 rep của nguồn và giữ measure_id để tránh đếm như mẫu độc lập. Required/extension riêng phải báo các nguồn ngoài tier; all trong cùng Run ID có đầy đủ nguồn.

Đã kiểm tra phép biến đổi policy trong bộ nhớ trên toàn bộ ma trận v1: 1.086 khóa thực thi nguồn vẫn duy nhất và cả 352 alias vẫn khớp nguồn theo khóa có wait PASSIVE. Kiểm tra này chưa phát hành CSV V3; bước triển khai cần kiểm chứng thêm các trường block, ID và SHA mới.

Tạo CSV V3 và SHA-256 mới sau phê duyệt vì bind, wait, số block và warm-up thay đổi điều kiện thực thi. CSV khóa V1 giữ nguyên. Đổi ID yêu cầu/nguồn hoặc dùng namespace V3 có khóa môi trường, tuyệt đối không nhập kết quả Pilot, Full cũ hay preflight vào rep mới.

## Hai block chính thức

1. Chạy TN01 đầy đủ một lần trước chiến dịch. Hai suite phải đạt, guard RAM/cgroup và kiểm tra môi trường hoạt động. Giữ kiểm tra riêng khi khởi động lại phiên nếu môi trường thay đổi.
2. Tạo hai hoán vị của toàn bộ danh sách measure độc lập, seed đề xuất 2026121001 và 2026121002. Chạy hết block 1 rồi block 2. Lưu lịch trước khi bắt đầu. Không chạy liền cả hai block của một cấu hình trước khi chuyển sang cấu hình khác.
3. Mỗi lần xuất hiện của một cấu hình trong một block là một tiến trình mới, cấp phát/first-touch ngoài timer, **hai warm-up và 10 rep**. Mỗi cấu hình có 20 rep và **bốn warm-up** tổng cộng. Giữ omp_get_wtime, xác thực đầu ra ngoài vùng kernel, quan sát team trong warm-up đầu và count compaction từng rep. Cấp phát scratch compiler bên trong omp_scan vẫn thuộc vùng đo và có nhãn riêng.
4. Raw key là (Run ID, protocol/environment ID, measure_id, block_id, rep_in_block). rep_in_block chạy 0–9. Lưu lần thử riêng và timestamp UTC đủ độ phân giải. Alias trỏ cùng nguồn cùng block. Summary ghi median hai block, pooled median của 20 rep, mean, Q1/Q3/IQR, SD mẫu, CV ở từng block và pooled, cùng Gap.
5. Resume chỉ chạy đơn vị (measure_id, block_id) thiếu hoặc chưa hợp lệ. Lần ngắt giữa một đơn vị giữ log lần thử và đo lại cả đơn vị đó theo quy tắc công bố trước, không ghép vài rep nhanh từ nhiều lần thử. Lưu rep hợp lệ của mọi lần thử vào hồ sơ; pooled summary chuẩn dùng đơn vị hoàn chỉnh đầu tiên qua guard của mỗi block.

| Phạm vi | Nguồn đo | Tiến trình block | Rep chính thức | Warm-up |
|---|---:|---:|---:|---:|
| Required | 869 | 1.738 | 17.380 | 3.476 |
| Extension đủ TN06 | 217 | 434 | 4.340 | 868 |
| All | 1.086 | 2.172 | 21.720 | 4.344 |
| Extension chờ TN06 | 202 | 404 | 4.040 | 808 |

Việc tách block tăng cấp phát, startup, xác thực và warm-up. ETA Full cũ một block không chuyển trực tiếp sang V3.

## Điều kiện dữ liệu hợp lệ

Correctness và team sai chặn nhóm liên quan; thiếu 10 rep duy nhất hoặc sai provenance làm đơn vị block chưa hợp lệ. RAM thiếu thì hoãn trước cấp phát; swap-in/out thay đổi hoặc major fault trong vùng rep làm lần thử không đủ điều kiện tổng hợp. Minor fault lưu chẩn đoán. Giữ log và mọi số đo cách ly cùng nguyên nhân.

Timeout 1.200 s cho một tiến trình cấu hình/block, gồm setup và xác thực. Lỗi hạ tầng hoặc paging được thử lại tối đa một lần sau khi xử lý nguyên nhân tạm thời, vẫn giữ tham số và lịch retry được công bố. Không retry chỉ vì CV hoặc Gap cao. Lỗi source/toolchain hoặc thay đổi host/policy tạo Run ID mới. Phần thiếu xuất theo nguồn/block, kéo theo trạng thái thiếu của alias và speedup cần baseline tương ứng.

Đạt Gap ≤25% nghĩa là cặp median đáp ứng chỉ báo đã định, còn cần xem CV/IQR. Gap >25% vẫn có rep hợp lệ và được xuất đầy đủ. Hai trường hợp đều tuân theo [kế hoạch phân tích độ bất định](UNCERTAINTY_ANALYSIS_PLAN.md). V3 không thay số liệu biến động thành PASS của giao thức V2.

## Xác nhận đại diện vượt cache

Sau phê duyệt và trước Full V3, chạy **một** nhóm xác nhận được khóa sẵn: Copy, Blocked, Blocked-opt, Blelloch × n=2^23 và 2^26 × p=4,12,14,16. Hai block 10 rep, hai warm-up/cấu hình/block; tổng 32 nguồn, 64 tiến trình, 640 rep, 128 warm-up. Seed riêng 2026121011/2026121012. Đây là kiểm tra khả năng thực thi và khảo sát biến động trong vùng lớn.

Guard từng kernel như giao thức hiện tại: 16n byte cho scan không scratch, 24n cho Hillis–Steele/omp_scan, 16n+8 next_pow2(n) cho Blelloch; Par3 32n, cộng 768 MiB dự phòng. Trần 2^27 chỉ thuộc mở rộng có guard. Nhóm đại diện không xác nhận đã đủ RAM cho mọi n=2^27 hoặc Par3. Đầu ra/team/lỗi/paging vẫn là điều kiện nghiêm ngặt; Gap là cột chất lượng. Không lặp nhóm để tìm tỷ lệ đạt mong muốn. Khi thiếu dữ liệu hoặc lỗi kỹ thuật, ghi rõ và xử lý theo quy tắc.

## TN06 và những việc cần triển khai

TN06 nằm trong extension và tách khỏi quyết định thu thập required. Sau khi môi trường V3 được khóa và nhóm đại diện qua kiểm tra kỹ thuật, đo V5/instrumented tại n=2^20 p=4/16, B mặc định, hai block A–B/B–A, 10 rep và hai warm-up/lượt. Báo overhead và phân tán, không dùng instrumented làm thời gian benchmark chính. Điều kiện diễn giải overhead riêng nằm trong kế hoạch bất định.

Cần triển khai phiên bản manifest/CSV, entry point V3 và tiêu chí chấp nhận nghiên cứu riêng sau phê duyệt. Gate V1/V2 hiện tại tiếp tục kiểm tra đúng phiên bản cũ. Smoke V3 phải thử hai block, hash ma trận, alias cùng block, summary pooled, coverage/missing theo nguồn/block và resume sau khi đã có một block. Chỉ sau kiểm tra đó mới tạo lệnh Full V3 thực thi được.
