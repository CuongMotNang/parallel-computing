# Nghiệm thu và lệnh vận hành

Chạy các lệnh sau từ thư mục `CuoiKi` trong Ubuntu/WSL2. Ma trận, bộ kiểm thử, driver benchmark, thu thập affinity/PMU, thống kê và biểu đồ đã có trong `experiments_v2/`.

## Kiểm tra và pilot

```bash
python3 experiments_v2/scripts/run.py matrix full
python3 experiments_v2/scripts/run.py run smoke --sanitize
python3 experiments_v2/scripts/run.py run pilot --reps 3 --order-seed 20261209 --dataset-seed 2026
```

Pilot dùng để xem điều kiện team, tính ổn định, cột paging/thời gian tiến trình và ước lượng thời gian trước khi chạy ma trận đầy đủ. Kiểm tra `state.json`, `tests/`, `raw/diagnostics.csv`, `raw/thread_phases.csv` và `raw/affinity.csv` của Run ID đó.

## Bộ chạy chính thức theo ma trận khóa

Trạng thái hiện tại **NO-GO**. Dùng bằng chứng xác nhận đạt khi điều kiện đo được nghiệm thu. Lệnh `run full` thuộc lưới lịch sử 1.438 cấu hình và đã được lưu trong hồ sơ Full cũ.

```bash
python3 experiments_v2/scripts/run.py locked required --execute --gate-run ACCEPTED_STABILITY_RUN_ID
python3 experiments_v2/scripts/run.py locked extension --execute --gate-run ACCEPTED_STABILITY_RUN_ID
```

Giữ cùng máy, phiên WSL và bản mã khi tiếp tục. Với những cấu hình hoãn vì RAM hoặc paging, giải phóng tài nguyên rồi dùng ID in ra đầu phiên chạy. Lệnh verify kiểm tra khóa rep trong CSV.

```bash
python3 experiments_v2/scripts/run.py resume <run-id>
python3 experiments_v2/scripts/run.py verify <run-id>
```

## Phạm vi đã sẵn sàng

- **TN01–TN07, TN09, TN10** có lưới, mã thực thi và đầu ra riêng. TN09 ghi nhận affinity ở mức vCPU của WSL2. Phân tích tách P-core/E-core cần nguồn ánh xạ vCPU tới nhân vật lý đã kiểm chứng.
- **TN08** có phép đo Copy, effective bandwidth và mô hình byte của thuật toán. Phần byte DRAM trực tiếp đang chờ IMC/PMU khả dụng. Xem `pmu.json` để đối chiếu kết quả khả năng bộ đếm.
- **TN02, TN08 ở n=2^27** phụ thuộc RAM/cgroup và paging của từng cấu hình, được xác nhận trước khi chạy chính thức. Probe của GCC 15.2 làm căn cứ dự trù scratch của OpenMP Scan.

## Hồ sơ bàn giao

| Tệp hoặc nhóm tệp | Nội dung |
|---|---|
| `Makefile`, `.gitignore`, `runs/.gitkeep` | Build riêng, quản lý đầu ra từng run |
| `protocol/matrix.py` | Ma trận, khóa cấu hình, mô hình bộ nhớ |
| `src/bench.c`, `src/team.c`, `src/team.h` | Benchmark, kiểm tra đầu ra, team và affinity |
| `src/kernels.c`, `src/kernels.h`, `src/tiled.inc`, `src/compaction.c` | Đối chứng TN05, đo pha TN06, tái sử dụng compaction gốc |
| `src/pmu_probe.c`, `tests/correctness.c` | Khả năng PMU và kiểm thử bổ sung |
| `scripts/run.py`, `scripts/storage.py`, `scripts/summarize.py` | Run ID, resume, kiểm tra dữ liệu, thống kê và biểu đồ |
| `docs/` | Bảy tài liệu audit, kiểm thử, phương pháp, ma trận, hiệu chỉnh báo cáo, tài nguyên và nghiệm thu |

Các tệp mới nằm trong `experiments_v2/`. Mã gốc, dữ liệu i5-1335U, báo cáo chương 1–4 và toàn bộ `GiuaKi` giữ nguyên tại bước nghiệm thu.

Lượt nghiệm thu đầu có smoke 57/57, hai suite tối ưu và ASan/UBSan đạt đủ số ca. Hồ sơ hiện có gồm Pilot, Full lịch sử, kiểm tra bộ chạy khóa và khảo sát/xác nhận môi trường. Xem [kết quả mới nhất và lệnh chạy](GO_NO_GO_DECISION.md).
