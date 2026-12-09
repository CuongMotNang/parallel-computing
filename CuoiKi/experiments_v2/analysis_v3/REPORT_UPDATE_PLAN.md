# Kế hoạch cập nhật báo cáo cuối kỳ

Bản LaTeX và bản PDF hiện tại giữ nguyên trong bước phân tích. Chương 5 hiện có khung Môi trường, Strong, Block và App. Chương 6, tóm tắt và phụ lục dữ liệu chưa có nội dung tổng hợp V3. Bản PDF đã biên dịch có 32 trang và còn ngữ cảnh máy i5-1335U ở phần kiến trúc. Cần gắn số đo lịch sử đúng máy và ngày; số đo V3 dùng i5-12500H/WSL2 theo manifest. [LaTeX Chương 5](../../report/chapters/ch5_experiments.tex) · [PDF hiện tại](../../report/main.pdf).

| Vị trí | Nội dung đề xuất | Bằng chứng cần gắn |
|---|---|---|
| Tóm tắt | Nêu 1.071 nguồn Combined và kết quả Fused/Par3 | [Kết quả cuối](FINAL_RESULTS_SUMMARY.md) |
| Chương 1 | Xác định câu hỏi và bối cảnh i5-12500H/WSL2 V3, giữ hồ sơ i5-1335U riêng | [Manifest và integrity](DATA_INTEGRITY_AUDIT.md) |
| Chương 2–3 | Phân biệt work/span, lý tưởng Amdahl, traffic logic và hiệu dụng. Làm rõ phạm vi cơ chế cache/SIMD | [So sánh thuật toán](ALGORITHM_COMPARISON.md) · [Threats](THREATS_TO_VALIDITY.md) |
| Chương 4 | Cập nhật số block, số warm-up, team/output guard, compiler scratch và policy. Thay khuyến nghị median bỏ qua biến động bằng quy tắc V3 | [Báo cáo phương pháp](FULL_ANALYSIS_REPORT.md) |
| Chương 5 | Mở rộng mục môi trường, correctness, size/strong/weak, ablation, B, Copy, bind, compaction và độ bất định | [Phân tích từng TN](PER_EXPERIMENT_ANALYSIS.md) · [Thư mục hình và bảng](README.md) |
| Phạm vi và hạn chế | Ghi một câu rằng TN06 chưa nghiệm thu trong điều kiện nghiên cứu hiện tại. Giữ các lượt kiểm chứng và kết quả chi tiết trong hồ sơ riêng. Chỉ trích dẫn kết quả timing đã kiểm chứng trong báo cáo chính | [Hồ sơ TN06 riêng](TN06_FINAL_STUDY.md) |
| Chương 6 | Kết luận có điều kiện theo luồng, B, n và baseline. Tách Linux native như hướng nghiên cứu | [Kết luận nghiên cứu](RESEARCH_FINDINGS.md) |
| Phụ lục B | Ma trận logic và nguồn, mã phép đo, các bảng hai block và link scripts tái tạo | [Alias map](tables/alias_map.csv) · [Inventory](ARTIFACT_MANIFEST.csv) |

Đề xuất kiểm tra lần cuối thông số máy, chính tả tên kernel và các câu “thắng” theo điều kiện IQR/Gap/CV. Xác minh link hình, đơn vị ms/µs, GB/s, p thực và scope scratch. Kiểm tra mọi số trích dùng cùng Run ID. Chỉ cập nhật hoặc biên dịch lại báo cáo khi có yêu cầu riêng.

## Hình và phạm vi đưa vào LaTeX

Ưu tiên [heatmap TN10](figures/TN10_fused_par3_heatmap.pdf) cùng [thời gian tuyệt đối và speedup](figures/TN10_compaction.pdf), [quá trình V0–V5](figures/TN05_evolution.pdf) cùng [ablation](figures/TN05_ablation.pdf), [efficiency hai baseline](figures/TN03_efficiency.pdf), [weak scaling](figures/TN04_weak.pdf) và [tile/barrier TN07](figures/TN07_tile_barriers.pdf). Dùng PDF vector và chú thích n, p, B, baseline, đơn vị. Ghi rõ B1/B2 là measurement block. IQR và vùng giữa hai tỷ lệ block đều là vùng mô tả.

Trong báo cáo chính, chỉ ghi TN06 chưa nghiệm thu ở phạm vi và hạn chế. Giữ các lần thử, chẩn đoán, biểu đồ A/A và quyết định trong [hồ sơ nghiên cứu riêng](TN06_FINAL_STUDY.md). Không đưa tỷ trọng pha chưa kiểm chứng vào báo cáo.
