# Bộ phân tích V3

**Điểm bắt đầu** [Tóm tắt](EXECUTIVE_SUMMARY.md) · [Báo cáo đầy đủ](FULL_ANALYSIS_REPORT.md) · [Kiểm toán](DATA_INTEGRITY_AUDIT.md).

- [TN01–TN10](PER_EXPERIMENT_ANALYSIS.md) · [So sánh thuật toán](ALGORITHM_COMPARISON.md) · [Tối ưu](OPTIMIZATION_ANALYSIS.md).
- [Độ bất định](STABILITY_ANALYSIS.md) · [Kết luận](RESEARCH_FINDINGS.md) · [TN06](TN06_FINAL_STUDY.md).
- [Threats to validity](THREATS_TO_VALIDITY.md) · [Kế hoạch cập nhật báo cáo](REPORT_UPDATE_PLAN.md).
- [Danh mục SHA-256 và script sinh từng artifact](ARTIFACT_MANIFEST.csv).

Nguồn chính `20261209T021743Z-v3-combined-c26893a2`. Các cột `measure_id`, `block_id` và `attempt_id` dẫn tới `../runs/20261209T021743Z-v3-combined-c26893a2/attempts/<measure_id>/<block_id>/<attempt_id>/stdout.txt` hoặc `summary/raw.csv`. Mốc so sánh còn có `baseline_measure_id` và hai attempt baseline. Một dòng alias dẫn đến cùng nguồn. [Bảng logic và baseline](tables/matched_ratios.csv).

Cách chạy lại từ WSL, trong thư mục này. Python 3.12+ và các thư viện NumPy, pandas, Matplotlib cho hình, cùng Poppler để đọc metadata PDF hiện tại. Pipeline chỉ đọc snapshot, raw, source, log và checksum.

```bash
python3 -B scripts/build.py
```

CSV dùng dấu phẩy, UTF-8, số theo hệ SI. `S1/S2/Sp` là hai tỷ lệ block và tỷ lệ pooled, đơn vị ×. `E1/E2/Ep` là tỷ phần. `bind`, `n`, `p` và `B` là các tọa độ thực nghiệm. IQR trong hình là phân bố rep, còn dải giữa hai tỷ lệ block là độ nhạy, không là CI. Bảng và hình TN06 có phạm vi riêng. Kết quả cá thể có Gap/CV cao vẫn được giữ. [Phương pháp](FULL_ANALYSIS_REPORT.md) · [Độ bất định](STABILITY_ANALYSIS.md).

Tài liệu Markdown và hình khoa học được sinh từ bảng bằng script. Bản báo cáo LaTeX/PDF và tất cả run gốc là đầu vào chỉ đọc.

## Bộ hồ sơ sau review

- [Biên bản review](FINAL_REVIEW_REPORT.md) · [Checklist](FINAL_ACCEPTANCE_CHECKLIST.md) · [Kết quả cuối](FINAL_RESULTS_SUMMARY.md) · [Thay đổi](ANALYSIS_CHANGELOG.md).
- [Hình heatmap TN10](figures/TN10_fused_par3_heatmap.pdf) · [Từng tọa độ retention và timing](tables/tn10_absolute_vs_seq.csv) · [Số tile/barrier theo B](tables/tn07_tile_work.csv).
- Hình đường dùng màu cố định theo thuật toán, B1 nét liền và B2 nét đứt. Nét chấm dành cho mốc lý tưởng hoặc B mặc định. B là block size thuật toán, B1/B2 là hai measurement block. Với timing, dải tô là IQR từng block. Với tỷ lệ, dải tô nối hai tỷ lệ cùng lịch. Các dải mô tả độ phân tán hay độ nhạy. Heatmap gắn dấu sao tại tọa độ đạt quy tắc bảo thủ được ghi trong chú thích.
- Kiểm tra tái lập byte-for-byte của script tạo bảng, báo cáo và hình bằng `python3 -B scripts/build.py --check-rebuild`. Thời điểm ghi vào biên nhận kiểm toán cuối thay đổi theo lần chạy. Manifest ghi hash, số dòng, nguồn và script tạo của từng artifact. Hình đủ điều kiện trích vào LaTeX có PDF vector. Hình TN06 chỉ thuộc hồ sơ riêng.
