# Quyết định GO/NO-GO trước chiến dịch

**NO-GO cho required và mọi phần extension.** PASSIVE/close thắng khảo sát 9/16 cặp nhưng chỉ đạt 12/32 cặp trong xác nhận độc lập. Gate yêu cầu 32/32, đúng đầu ra/team và không lỗi, timeout hoặc paging. Ba điều kiện kiểm tra dữ liệu đã đạt, còn độ ổn định chưa đạt.

| Phạm vi | Quyết định | Điều kiện để tiếp tục |
|---|---|---|
| Required, 869 cấu hình | **NO-GO** | Xác nhận độc lập đạt với môi trường được khóa. Sau đó kiểm tra workload vượt cache dưới guard RAM. |
| TN07 Block size, 165 phép đo mới | **NO-GO** | Qua gate nền. Khi chạy all, 15 alias B mặc định dùng nguồn cùng Run ID. |
| n=2^27, 37 phép đo mới | **NO-GO** | Qua gate nền, hoàn tất kiểm tra n=2^23 và 2^26, đủ RAM theo thuật toán lúc chạy. |
| TN06, 15 phép đo | **NO-GO** | Chỉ hiệu chỉnh lại V5/instrumented sau khi môi trường nền đạt. Chặn extension chứa TN06, phần required có gate riêng. |
| TN08 byte DRAM trực tiếp | **NO-GO** | Cần IMC khả dụng và cách chuyển event thành byte đã xác thực. Phần effective bandwidth vẫn thuộc lưới khóa. |

Không chạy nhóm workload lớn hoặc TN06 trong phiên này và không thử lại preflight để tìm PASS. Nếu cần tiếp tục trên WSL2, thực hiện trong cửa sổ ít tải host đã xác nhận với người dùng và ghi trạng thái nguồn điện. Khuyến nghị chuyển sang **Linux native hoặc một máy đo riêng** nếu tải host và sai lệch hai block vẫn khó kiểm soát. Môi trường mới cần xác nhận độc lập bằng cùng ngưỡng.

## Lệnh chính thức sau khi có bằng chứng GO

Chạy từ `CuoiKi`. Thay `ACCEPTED_STABILITY_RUN_ID` bằng ID thực sự đạt và khớp phiên bản runner/ma trận. ID của đợt này sẽ bị gate từ chối.

```bash
python3 experiments_v2/scripts/run.py locked required --execute --gate-run ACCEPTED_STABILITY_RUN_ID
python3 experiments_v2/scripts/run.py locked extension --execute --gate-run ACCEPTED_STABILITY_RUN_ID
python3 experiments_v2/scripts/run.py locked all --execute --gate-run ACCEPTED_STABILITY_RUN_ID
python3 experiments_v2/scripts/run.py status LOCKED_RUN_ID
python3 experiments_v2/scripts/run.py resume LOCKED_RUN_ID
python3 experiments_v2/scripts/run.py verify LOCKED_RUN_ID
```

Số lượng giữ theo v1: required 17.380 rep và 1.738 warm-up, extension 4.340 rep và 434 warm-up. Lệnh cũ `run full` tái tạo lưới lịch sử 1.438 cấu hình. Chiến dịch mới dùng entry point `locked` có gate.

[Môi trường](HOST_ENVIRONMENT_CHECK.md) · [Chọn policy](WAIT_POLICY_COMPARISON.md) · [Xác nhận](STABILITY_CONFIRMATION.md) · [Trạng thái protocol](FINAL_PROTOCOL_STATUS.md)
