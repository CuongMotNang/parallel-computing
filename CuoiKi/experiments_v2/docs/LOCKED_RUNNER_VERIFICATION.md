# Nghiệm thu runner theo ma trận khóa

Biên bản bên dưới ghi phiên runner trước khi có gate bắt buộc. Bản hiện tại yêu cầu thêm `--gate-run` với bằng chứng ổn định độc lập cho required/extension/all. [Quyết định và lệnh hiện hành](GO_NO_GO_DECISION.md)

Entry point là `scripts/run.py locked {required,extension,all,smoke}`. Runner kiểm SHA-256 của ma trận và đọc đủ 1.438 khóa logic, kiểm metadata, cấu hình gốc, điều kiện thực thi tương đương của alias và tính duy nhất của nguồn đo. Reader từ chối bản sao CSV đã sửa một byte. Lưới chọn đúng 869/217/1.086 phép đo độc lập theo tier. Lệnh chính thức cần `--execute`; kiểm tra gọi all thiếu cờ đã bị từ chối trước khi tạo Run ID.

Snapshot mỗi Run ID có CSV, kịch bản, mã nguồn, hash binary và manifest seed/thứ tự. `verify` kiểm snapshot và so rep, thời gian, count, team của raw với kết quả chấp nhận. Summary ghi `measure_id`, `action`, `tier`; raw timing chỉ ghi các nguồn đo vật lý. Median và baseline được tính trên các tọa độ logic sau khi ánh xạ, với cùng rep của nguồn. Tỷ lệ CV có thể tính từ `stdev_s/mean_s`. Timeout 1.200 s, RAM guard, paging guard và validation 20 rep được giữ. Runner lưu nguyên nhân thiếu theo từng ID. Một lỗi hạ tầng có thể thử lại qua resume. Lỗi đầu ra/team/dữ liệu chặn phiên locked.

Đã kiểm tra projection của ba tier với dữ liệu trống để xác minh coverage và lý do nguồn ngoài tier. Riêng extension có 251 yêu cầu logic, 217 phép đo mới và 15 nguồn alias TN07 ngoài tier. Các mục đó được đánh dấu `source_outside_selected_tier`. Dùng all để các nguồn xuất hiện trong cùng Run ID. [Kịch bản khóa](EXPERIMENT_PLAN_FINAL.md) · [Ma trận](FINAL_EXPERIMENT_MATRIX.csv)

Giữ cách tổ chức **20 rep trong một block duy nhất với hai warm-up**. Đề xuất 2×10 chưa được áp dụng vì nó thay đổi warm-up, lịch, khóa rep và phương pháp tổng hợp. Hai block độc lập chỉ dùng trong preflight và kiểm tra instrumentation theo kế hoạch hiện hành.

## Smoke và resume thực tế

Run `20261208T235830Z-locked-smoke-9f9cb69a` dùng 11 phép đo nguồn. Đã chủ động ngắt tại 2/11 sau khi hai file cấu hình được chấp nhận. `verify` xác nhận 40 rep lúc ngắt. `resume` thực thi đúng 9 cấu hình còn thiếu và giữ nguyên hash của hai file đã lưu. Journal có đúng 11 lần bắt đầu cấu hình. `verify` cuối xác nhận **11/11 và 220 rep duy nhất**, summary có **27 yêu cầu logic**, gồm 16 alias, và cả hai suite TN01 hoàn tất. Lần resume tiếp theo báo run đã hoàn thành. [Journal](../runs/20261208T235830Z-locked-smoke-9f9cb69a/events.jsonl) · [Coverage](../runs/20261208T235830Z-locked-smoke-9f9cb69a/summary/coverage.csv) · [Thống kê có nguồn alias](../runs/20261208T235830Z-locked-smoke-9f9cb69a/summary/statistics.csv)
