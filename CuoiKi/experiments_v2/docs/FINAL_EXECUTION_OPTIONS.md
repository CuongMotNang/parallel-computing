# Phương án hoàn thành bài tập lớn

**Đề xuất chọn B, thu thập WSL2 theo V3 sau khi phê duyệt**, với hiệu năng và độ biến động là hai kết quả cùng được báo cáo. Dữ liệu hiện có hỗ trợ hoàn thành một nghiên cứu thực nghiệm có giới hạn rõ trên máy sẵn có; chúng cũng cho thấy chi phí của việc tiếp tục tìm đủ 32/32 trong cùng môi trường. Nếu sẵn một máy Linux riêng dễ tiếp cận, phương án A có lợi cho mục tiêu phân biệt các tối ưu nhỏ.

| Tiêu chí | A · Linux native hoặc máy đo riêng, giao thức nghiêm ngặt | B · WSL2, giao thức V3 nghiên cứu biến động |
|---|---|---|
| Mục tiêu | Đo hiệu năng lặp lại để phân hạng kernel và tối ưu dưới điều kiện chặt | Định lượng hiệu năng và mức lặp lại trong điều kiện WSL2 ghi nhận được |
| Chuẩn nghiệm thu | Giữ preflight 32/32 Gap≤25%, correctness/team/paging và nguồn lực nghiêm ngặt | Correctness/team/paging/toàn vẹn nghiêm ngặt; Gap25 dùng chỉ báo chất lượng và quy tắc hạn chế kết luận |
| Chi phí chuẩn bị | Cần quyền tiếp cận máy/OS, cài toolchain, build, kiểm tra đúng, host telemetry và preflight mới | Dùng máy hiện tại, cần triển khai runner hai block, CSV/gate V3 và smoke/resume |
| Giá trị nghiên cứu | Thuận lợi hơn để phân tích hiệu ứng nhỏ nếu môi trường thực sự qua gate | Có thêm bằng chứng về độ nhạy block, policy và chi phí đồng bộ, cùng phân tích hiệu năng CPU |
| Hạn chế | Linux native chưa được đo; chưa đảm bảo sẽ đạt 32/32. Máy khác thay CPU/RAM/cache làm thay phạm vi kết luận | Biến động còn cao ở một số tọa độ; PASSIVE có thể tăng chi phí nhiều lần trên workload nhỏ; phân hạng có thể chưa rõ |
| Khả năng hoàn thành báo cáo | Phụ thuộc có máy và thời gian chuyển môi trường; phù hợp khi ưu tiên kết luận tối ưu với độ phân giải cao | Khả thi hơn trên cơ sở công cụ/dữ liệu hiện có, với kết luận có điều kiện và báo đủ mọi điểm chất lượng thấp |
| Dữ liệu cũ | Là hồ sơ khảo sát WSL2 độc lập, không trộn với máy mới | Là căn cứ thiết kế V3, không dùng thay rep chính thức mới |
| TN06 | Vẫn cần nghiệm thu overhead riêng | Tách extension, có thể để chưa nghiệm thu mà required vẫn hoàn tất |

Việc đổi mục tiêu cần người dùng phê duyệt vì tiêu chí “hoàn thành nghiên cứu” của V3 khác giao thức trước. Các NO-GO 17/12/21/27/22/29 vẫn giữ nguyên. Chọn B không xác nhận WSL2 có hiệu năng ngang Linux native hoặc đã xác định được nguyên nhân nhiễu.

## Chi phí đo theo V3

| Phạm vi | Nguồn độc lập | Rep | Warm-up | Tiến trình cấu hình/block |
|---|---:|---:|---:|---:|
| Required | 869 | 17.380 | 3.476 | 1.738 |
| Extension chưa gồm TN06 | 202 | 4.040 | 808 | 404 |
| TN06 chờ nghiệm thu | 15 | 300 | 60 | 30 |
| All nếu TN06 được nghiệm thu | 1.086 | 21.720 | 4.344 | 2.172 |

Ngoài lưới chính thức, nhóm đại diện n=2^23/2^26 có 640 rep và 128 warm-up. Hai suite TN01 chạy trước chiến dịch. Hiệu chỉnh overhead TN06 khi được phép có thêm 80 rep và 16 warm-up.

Chưa có ETA đủ căn cứ dưới PASSIVE/spread và hai block. Mô hình khoảng 23 phút required hoặc 34 phút all từ Full cũ thuộc policy/cách tổ chức cũ, không phải ngân sách V3. Nhóm đại diện sẽ cung cấp elapsed tiến trình, warm-up/setup gộp và tốc độ ở working set lớn để lập dự toán có độ bao phủ rõ. Các cấu hình ngoài nhóm đại diện vẫn cần mô hình ngoại suy có ghi giả định. RAM tiếp tục có guard theo từng kernel; max footprint hiện tính là 2 GiB required và 3 GiB extension, cộng dự phòng 768 MiB.

## Những thay đổi cần phê duyệt và triển khai

1. Chấp nhận mục tiêu V3 và PASSIVE/spread làm nền, TN09 giữ ba bind với wait PASSIVE, cùng cách diễn giải Gap25 và bất định đã đề xuất.
2. Chấp nhận lịch toàn cục hai block ×10 rep, hai warm-up ở mỗi block, seed lịch riêng và đề xuất nhóm xác nhận vượt cache.
3. Sau phê duyệt, tạo ma trận/manifest/giao thức V3 với SHA mới, rà soát 1.438 yêu cầu và 352 alias theo khóa wait/bind/block/affinity mới. Giữ CSV và gate cũ nguyên trạng.
4. Triển khai lưu dữ liệu/resume theo (measure_id,block_id), xác minh raw keys, xuất summary pooled/per-block, Gap/CV/IQR, quality flags, coverage và missing reasons. Gate V3 phải kiểm tra điều kiện kỹ thuật và đúng phiên bản, không dùng một hồ sơ V2 FAIL làm bằng chứng V2 PASS.
5. Smoke reader/hash/alias cho cả hai block, ngắt sau một block rồi resume, kiểm tra không đo lại block đã chấp nhận. Đo nhóm đại diện một lần theo lịch đã khóa, cập nhật dự toán với giới hạn bao phủ.
6. Chỉ thực thi Full khi có lệnh được cho phép sau nghiệm thu công cụ. Required có thể hoàn tất với các cờ Gap cao và phần thảo luận bất định. TN06 mở riêng sau đánh giá overhead, không làm cản required.

Phiên bàn giao này chỉ phân tích hồ sơ và tạo bốn tài liệu đề xuất. Không có lệnh Full V3 thực thi được ở thời điểm này vì runner và gate hiện tại vẫn kiểm giao thức cũ.

[Phân tích cuối](STABILITY_FINAL_ANALYSIS.md) · [Đề xuất V3](EXPERIMENT_PROTOCOL_V3_PROPOSAL.md) · [Kế hoạch bất định](UNCERTAINTY_ANALYSIS_PLAN.md)
