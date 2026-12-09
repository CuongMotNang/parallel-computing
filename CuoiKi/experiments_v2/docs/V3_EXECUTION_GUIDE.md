# Chạy V3 trực tiếp từ terminal WSL

Có thể đóng Chrome, VS Code và Codex, giữ terminal WSL. Giữ nguồn/build toolchain, AC/power plan, CPU/cgroup như bằng chứng; runner kiểm tra lại và từ chối nếu khác. Không cần mở IDE hay dịch vụ Codex. Lệnh dưới là chiến dịch chính thức **combined 1.071 nguồn**, hai lịch toàn cục seed 2026121001/2026121002, khóa phạm vi trước block 1; không gồm TN06 chưa nghiệm thu.

```bash
cd /mnt/c/Users/Cuongdz/parallel-computing/CuoiKi/experiments_v2
bash scripts/v3_terminal.sh run combined --execute --gate-run 20261209T020122Z-v3-large-a0e09c94
```

Muốn chỉ required, thay `combined` bằng `required` (869); chỉ extension không TN06 dùng `extension-no-tn06` (202). Mỗi lệnh tạo Run ID riêng, in ngay đầu. Extension chạy sau required không bổ sung cùng Run ID, không có hai lịch toàn cục như combined/all và không lấy baseline Run ID khác. All/TN06 hiện bị chặn có chủ đích; không đổi gate để ép chạy.

```bash
# Thay RUN_ID bằng Run ID mới do lệnh chính thức in ra
bash scripts/v3_terminal.sh status RUN_ID
bash scripts/v3_terminal.sh resume RUN_ID
bash scripts/v3_terminal.sh verify RUN_ID
```

Ctrl+C dừng, giữ stdout/stderr và mọi attempt. Resume dùng cùng lịch/phạm vi, bỏ qua block đã chấp nhận, đo lại toàn bộ đơn vị bị ngắt; không ghép rep. Retry tối đa một lần cho interruption/timeout/paging/hạ tầng sau xử lý nguyên nhân; lỗi correctness/team/source phải điều tra và tạo Run ID mới khi đổi mã/môi trường. Không resume chỉ để giảm Gap/CV. Nếu RAM hoãn, xem missing reasons và giải phóng ứng dụng phù hợp rồi resume. Block 2 chỉ bắt đầu khi toàn bộ block 1 được chấp nhận.

`verify` xác minh tính hợp lệ của dữ liệu hiện có, kể cả run chưa đủ. Chỉ gọi hoàn tất khi status có đủ 2×nguồn và `summary/coverage.json` có `independent_complete` bằng số nguồn; xem `summary/missing.csv` và coverage logical để biết baseline/alias ngoài scope. Baseline thiếu để trống, không nhập dữ liệu run khác.

Kết quả: `runs/RUN_ID/attempts` giữ mọi lần thử; `summary/raw.csv` chỉ rep độc lập; `statistics.csv` per-block/pooled; `logical_statistics.csv` có alias; `pairs.csv` có Gap/drift; `coverage.csv`, `coverage.json`, `missing.csv`; `uncertainty.png` thể hiện median/IQR và Gap cao. `sessions` có telemetry host/guest và sampler overhead. Mỗi lần resume tạo telemetry session riêng.

Kiểm tra bằng chứng bàn giao (chỉ đọc):

```bash
bash scripts/v3_terminal.sh verify 20261209T020122Z-v3-large-a0e09c94
bash scripts/v3_terminal.sh verify 20261209T020637Z-v3-profiling-11c5fc35
python3 scripts/test_v3.py
```

Không chạy script verification resume trên run chính thức. Không đổi CSV/protocol/seal sau niêm phong. SHA CSV `b1c3b38c5198064726bf9d3fb51b43f4ccb36d827f0dab3b52162af3eb2873dc`; protocol `85f756b2ef3f3efdd94333b1e9e4a97338fc139298b75b9c050af6e0a9ead515`. Không tự động khởi chạy Full V3 trong phiên bàn giao này.

## Bộ hồ sơ

- [Giao thức chính thức](EXPERIMENT_PROTOCOL_V3.md)
- [CSV V3](FINAL_EXPERIMENT_MATRIX_V3.csv)
- [Nghiệm thu runner](V3_RUNNER_VERIFICATION.md)
- [Workload lớn](V3_LARGE_WORKLOAD_REPORT.md)
- [Overhead TN06](V3_PROFILING_OVERHEAD.md)
- [Dự toán tài nguyên](V3_RESOURCE_ESTIMATE.md)
- [Quyết định GO/NO-GO](V3_GO_NO_GO.md)
- Hướng dẫn thực thi này là tệp thứ tám; [SHA-256 bộ bàn giao](V3_SHA256SUMS.txt), [receipt kiểm tra](V3_DELIVERY_CHECK.json).
