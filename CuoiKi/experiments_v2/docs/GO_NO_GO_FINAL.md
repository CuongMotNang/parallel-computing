# Quyết định nghiệm thu cuối

Biên bản lịch sử của lượt nghiệm thu trước. Dùng [GO_NO_GO_DECISION.md](GO_NO_GO_DECISION.md) cho kết quả xác nhận mới và lệnh có `--gate-run`.

**NO-GO cho Full required và mọi phần mở rộng theo điều kiện đo hiện tại.** Preflight hoàn thành đủ 640 rep và các kiểm tra dữ liệu đều đạt, nhưng chỉ **17/32 cặp** đạt ngưỡng chênh median 25%. Gate giữ nguyên sau khi xem kết quả.

| Phạm vi | Quyết định | Điều kiện còn thiếu |
|---|---|---|
| Required, 869 phép đo | **NO-GO** | Cần hai block kiểm tra ổn định mới đạt 32/32. Kết quả không đạt ở cả p=4,12,14,16. |
| Extension TN06, 15 phép đo | **NO-GO** | Phải qua gate nền và hiệu chỉnh V5/instrumented ổn định. Phép đo ghép cặp hiện đổi dấu ở p=4 và có baseline dao động mạnh ở p=16. |
| Extension TN07, 165 phép đo mới | **NO-GO** | Cần qua gate nền trước khi xếp hạng B. Một run extension riêng báo 15 điểm mặc định thiếu nguồn đo do các alias phụ thuộc tier required. Dùng all để tính lưới TN07 hoàn chỉnh trong một Run ID. |
| Extension n=2^27, 37 phép đo mới | **NO-GO** | Cần qua gate nền và đủ RAM theo guard từng kernel. Max 3,75 GiB khả dụng cho Hillis–Steele, Blelloch, OpenMP Scan. |
| DRAM trực tiếp trong TN08 | **NO-GO** | Guest chưa có nguồn IMC đo được. Lưới có effective bandwidth và mô hình byte thuật toán. |

Bộ chạy đã qua smoke, gồm kiểm SHA-256, alias, coverage và resume với 220 rep duy nhất. Gate còn thiếu cho phần bắt buộc là độ ổn định môi trường. [Preflight](STABILITY_PREFLIGHT_REPORT.md) · [Overhead TN06](PROFILING_OVERHEAD_REPORT.md) · [Runner](LOCKED_RUNNER_VERIFICATION.md) · [Ma trận khóa](FINAL_EXPERIMENT_MATRIX.csv)

## Tổng số chính thức

| Tier | Cấu hình độc lập | Rep | Warm-up |
|---|---:|---:|---:|
| required | 869 | 17.380 | 1.738 |
| extension | 217 | 4.340 | 434 |
| all | 1.086 | 21.720 | 2.172 |

20 rep và hai warm-up mỗi cấu hình, cùng hai suite TN01 cho mỗi run. 352 alias dùng dữ liệu đó theo ID nguồn. Policy nền, SHA ma trận và cách tổ chức rep giữ theo phiên bản đã khóa.

## Vận hành sau khi qua gate

Chạy từ `CuoiKi` trong WSL2. Các lệnh required/extension/all tạo Run ID độc lập theo phần chọn. Lệnh all giữ đủ nguồn alias trong cùng Run ID. Các lệnh cần lựa chọn có chủ đích sau nghiệm thu môi trường.

```bash
python3 experiments_v2/scripts/run.py locked required --execute --gate-run ACCEPTED_STABILITY_RUN_ID
python3 experiments_v2/scripts/run.py locked extension --execute --gate-run ACCEPTED_STABILITY_RUN_ID
python3 experiments_v2/scripts/run.py locked all --execute --gate-run ACCEPTED_STABILITY_RUN_ID
```

Dùng chính Run ID đã in. Status đếm số bản ghi đã chấp nhận ngay cả khi runner đang đo. Coverage và danh sách thiếu nằm ở `summary/coverage.csv` và `summary/missing.csv` sau khi kết thúc hoặc ngắt được xử lý.

```bash
python3 experiments_v2/scripts/run.py status RUN_ID
python3 experiments_v2/scripts/run.py resume RUN_ID
python3 experiments_v2/scripts/run.py verify RUN_ID
watch -n 5 python3 experiments_v2/scripts/run.py status RUN_ID
```

Run Full cũ đã hoàn tất trước nhiệm vụ này. Chỉ dùng dữ liệu cũ cho khảo sát và dự trù. Giai đoạn nghiệm thu hiện tại thực thi preflight, so sánh instrumentation, lưới chẩn đoán nhỏ và smoke của runner khóa.
