# Kiểm toán bản báo cáo cuối kỳ sau cập nhật V3

**Kết quả:** Đã biên dịch và kiểm tra [report/main.pdf](report/main.pdf), khổ A4, 53 trang. Bản PDF lưu trước cập nhật có 32 trang. Biên dịch sạch từ nguồn LaTeX trước cập nhật bằng cùng quy trình hiện tại cho 38 trang. Hai con số cũ được ghi riêng vì bản PDF lưu sẵn và trạng thái nguồn trước khi sửa không cùng số trang.

- Run được phân tích: `20261209T021743Z-v3-combined-c26893a2`.
- SHA-256 PDF cuối: `f114e4cf9efe3abdef222ae0d406936d65b4479c31dabfc4f85704632001d9ff`.
- Bản sao trước sửa: [report_before_v3_20261209T092115Z](report_before_v3_20261209T092115Z/), đủ 48/48 file đúng SHA-256. [Inventory trước sửa](report_before_v3_20261209T092115Z.sha256.json)

## Phạm vi thay đổi

So sánh `git diff --no-index` và SHA-256 với bản sao. Bốn file LaTeX hiện có thay đổi gồm `chapters/ch5_experiments.tex`, `chapters/ch6_conclusion.tex`, `frontmatter/abstract.tex` và `appendix/appB_data.tex`. Bổ sung 15 bảng và 12 hình. [Nhật ký chi tiết](REPORT_UPDATE_CHANGELOG.md)

Toàn bộ Chương 1–4, trang bìa và thông tin sinh viên, lời cảm ơn, phân công, danh sách viết tắt, Phụ lục A, `main.tex`, `preamble.tex` và bibliography có SHA-256 khớp bản trước sửa. So với bản tái biên dịch sạch trước sửa, phần chữ trích xuất và ảnh render của trang bìa cùng 23 trang thuộc Chương 1–4 khớp từng trang. Mục lục và danh mục tự cập nhật khi Chương 5–6 và Phụ lục B có thêm nội dung.

## Số liệu và nguồn dẫn

- Kiểm tra đủ 1.071 nguồn, 2.142 đơn vị nguồn–block và 21.420 lần lặp, mỗi nguồn–block có các chỉ số lần lặp 0–9. Đối chiếu ma trận và manifest cho thấy 15 nguồn TN06 nằm ngoài Combined, còn 352 alias tham chiếu nguồn đã đo. [Coverage](experiments_v2/analysis_v3/tables/coverage_by_TN.csv) · [Kiểm toán baseline](experiments_v2/analysis_v3/tables/final_baseline_audit.csv)
- Tái tính 2.229 hàng tỷ lệ từ raw, khớp chiều baseline/target, hai median theo block và median gộp trực tiếp của 20 rep. So các mốc theo từng TN gồm Seq, self, weak scaling, (B_0), Copy, binding và compaction. 495 phép self cũ sai (B) ở TN07 được loại khỏi phép phân tích. [Ngoại lệ](experiments_v2/analysis_v3/tables/legacy_baseline_exceptions.csv)
- Dùng lại công thức và ngưỡng đã khóa. Tái tạo các bảng bằng phép đọc CSV, kiểm tra bốn nhóm Gap/CV (772,99,157,43), giữ đủ 200 nguồn Gap cao. Đối chiếu số liệu dùng chung giữa tóm tắt, Chương 5 và Chương 6 qua các macro cùng nguồn, với dấu phẩy thập phân trong bản in. [Script tạo bảng](report/generated/build_v3_tables.py) · [Bản đồ bằng chứng, 141 mục](REPORT_EVIDENCE_MAP.csv)
- Kiểm tra 13 PDF vector nguồn. 12 hình được đưa vào báo cáo khớp từng byte với bản trong `analysis_v3`. Kiểm tra caption, label và tham chiếu của cả 27 bảng/hình mới. TN06 được nêu về phương pháp và hạn chế, không dùng làm kết quả định lượng đã nghiệm thu. [Hồ sơ TN06](experiments_v2/analysis_v3/TN06_FINAL_STUDY.md)

## Biên dịch và kiểm tra trình bày

Dùng `latexmk -pdf` với pdfTeX 1.40.28 (TeX Live 2025/Debian), T5 theo preamble hiện có và BibTeX. Biên dịch trong bản sao sạch để output cũ không đưa lệnh của biblatex vào danh mục của bản hiện tại. PDF cuối đã được đối chiếu byte với bản biên dịch sạch. [Log cuối](report/main.log)

Đã render đủ 53 trang, rà các danh mục, trang chuyển chương, bảng, heatmap và đường đồ thị. Các bảng và hình mới không tràn khung hoặc bị cắt. Không có trang trắng, glyph thiếu, tham chiếu/citation chưa xác định hay label trùng. Poppler xác nhận ảnh raster duy nhất trong PDF là logo bìa có sẵn. Các biểu đồ vẫn là vector.

Log còn hai cảnh báo `Overfull hbox` kế thừa, ở URL trong phần phân công và một đoạn định nghĩa trong Chương 2. Chúng xuất hiện giống hệt khi biên dịch nguồn trước sửa và không làm mất chữ khỏi trang. Tùy chọn lớp `13pt` tiếp tục có cảnh báo chưa được dùng như trong bản tái biên dịch trước sửa. Giữ các tệp liên quan theo yêu cầu bảo toàn phần đầu.

## Bảo toàn dữ liệu và các giới hạn còn lại

Đối chiếu SHA-256 sau cập nhật khớp 15.929 file đầu vào trong `experiments_v2`, gồm 98 file trong `analysis_v3` và 13.705 file trong toàn bộ thư mục run. Riêng 8.635 file Combined còn được đối chiếu với inventory lịch sử và đều khớp. Ngoài ra, 53 file trong các cây source và kết quả ngoài `experiments_v2` khớp inventory trước sửa. Repository giữ nguyên HEAD. Không có lượt benchmark hoặc dữ liệu TN06 mới.

Kết quả vẫn giới hạn trong môi trường WSL2 và ma trận V3. Báo cáo phân biệt throughput hiệu dụng với lưu lượng DRAM, số barrier theo mã với thời gian chờ, và xu hướng quan sát với thắng theo quy tắc bảo thủ. Lý do TN06 chưa nghiệm thu và các đối chứng cần trong tương lai được ghi ở Chương 5–6 và hồ sơ nghiên cứu riêng.
