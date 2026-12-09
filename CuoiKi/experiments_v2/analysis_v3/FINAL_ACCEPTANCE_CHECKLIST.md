# Checklist nghiệm thu phân tích V3

- [x] Đối chiếu số nguồn, block, rep, alias và cấu hình logic với raw và ma trận. [Số đếm](tables/final_review_checks.json)
- [x] Tái tính median 20 rep, tỷ lệ hai block, hướng, IQR, sensitivity envelope và cờ so sánh bảo thủ. [Kiểm tra độc lập](scripts/review_metrics.py)
- [x] Kiểm toán 2,229 hàng baseline theo phạm vi, không thiếu baseline. TN07 dùng so B mặc định, loại các self legacy lệch B. [Theo TN](tables/final_baseline_audit.csv) · [Ngoại lệ](tables/legacy_baseline_exceptions.csv)
- [x] Đủ 108 tọa độ TN10, 216 đối chiếu Seq tách theo kernel và heatmap dấu sao đúng lưới. [Lưới](tables/tn10_fused_par3_grid.csv) · [Thời gian tuyệt đối](tables/tn10_absolute_vs_seq.csv)
- [x] TN05 có chuỗi V0–V5, ablation và so hai kernel gốc với provenance. [Phân tích](OPTIMIZATION_ANALYSIS.md)
- [x] Bổ sung efficiency, vùng thắng chắc, plateau, bước tăng p và aggregate throughput TN02–TN04. [Scalability](ALGORITHM_COMPARISON.md)
- [x] TN07 đủ 180 cấu hình với pB, K, barrier, tile cuối, I/O và timing. [Bảng TN07](tables/tn07_tile_work.csv)
- [x] Tái phân loại Gap/CV, giữ 200 high-Gap sources trong kết quả chính. [Bốn nhóm](tables/gap_cv_classes.csv)
- [x] Xuất hình thống nhất màu, nét và đơn vị. Kiểm tra PDF vector trong pipeline. [Quy ước](README.md) · [Manifest](ARTIFACT_MANIFEST.csv)
- [x] Verify SHA-256 Combined và báo cáo hiện tại sau phân tích. [Receipt](tables/preservation.json)
- [x] TN06 giữ hồ sơ riêng và xuất hiện ở phạm vi/hạn chế trong kế hoạch cập nhật. [Kế hoạch](REPORT_UPDATE_PLAN.md)
