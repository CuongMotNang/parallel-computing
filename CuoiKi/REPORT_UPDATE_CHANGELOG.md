# Cập nhật báo cáo cuối kỳ từ Combined V3

Bản sao trước cập nhật nằm ở [report_before_v3_20261209T092115Z](report_before_v3_20261209T092115Z/). Bản PDF cũ lưu trong thư mục đó có 32 trang. Tệp inventory cùng tên với hậu tố `.sha256.json` ghi hash của 48 file trong bản sao và các đầu vào được bảo vệ.

## Tệp nội dung và đầu ra đã cập nhật

| Tệp | Thay đổi |
| --- | --- |
| [report/chapters/ch5_experiments.tex](report/chapters/ch5_experiments.tex) | Môi trường, thiết kế TN01--TN10, giao thức, baseline, phân tích kết quả từng TN, độ bất định, thảo luận và hạn chế. Giữ các nhãn LaTeX đã tồn tại cho Chương 5. |
| [report/chapters/ch6_conclusion.tex](report/chapters/ch6_conclusion.tex) | Trả lời mục tiêu ban đầu, tổng kết số liệu V3 và hướng kiểm chứng tiếp theo. |
| [report/frontmatter/abstract.tex](report/frontmatter/abstract.tex) | Bổ sung tóm tắt tiếng Việt dưới tiêu đề và mục lục cũ. |
| [report/appendix/appB_data.tex](report/appendix/appB_data.tex) | Phạm vi nguồn và alias, khóa truy vết, chỉ mục bảng bằng chứng, lát weak scaling và compaction, hình efficiency bổ sung. |
| [report/generated/](report/generated/) | Thêm `build_v3_tables.py`, `v3_results.tex` và `v3_host_inventory.json`. Các số liệu được đóng gói sẵn cho LaTeX. Snapshot máy là dữ liệu kiểm tra lại từ Windows trong lần cập nhật. |
| [report/figures/v3/](report/figures/v3/) | Thêm 12 PDF vector, đối chiếu byte với artifact nguồn. Chọn quan hệ số tile với thời gian cho TN07, vì bảng đi kèm đã liệt kê (B) và tỷ lệ theo baseline mặc định. |
| [report/main.pdf](report/main.pdf) | Bản biên dịch hoàn chỉnh. Đồng bộ `main.aux`, `main.bbl`, `main.log`, `main.lof`, `main.lot`, `main.out` và `main.toc` theo bản cuối. |
| [REPORT_EVIDENCE_MAP.csv](REPORT_EVIDENCE_MAP.csv) | Nối bảng, số liệu, hình và diễn giải từ mã nguồn với artifact cùng bộ lọc tương ứng. |
| [REPORT_FINAL_AUDIT.md](REPORT_FINAL_AUDIT.md) | Kết quả diff, đối chiếu số liệu và kiểm tra biên dịch/PDF. |

Chương 1–4, trang bìa, thông tin sinh viên, `main.tex`, `preamble.tex`, bibliography và Phụ lục A được bảo toàn theo SHA-256. Các số thứ tự mục, bảng, hình, tham chiếu và danh mục do LaTeX tạo.

## Tái tạo từ WSL

Khi cần tái tạo các số liệu report từ artifact có sẵn, chạy từ thư mục `CuoiKi`.

```bash
python3 -B report/generated/build_v3_tables.py
```

Để chỉ biên dịch LaTeX, các giá trị và PDF vector đã có sẵn trong thư mục báo cáo. Bản cuối dùng pdfLaTeX với mã hóa T5 của preamble hiện tại và BibTeX cho bibliography.

```bash
cd report
BIBINPUTS=..: latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex
```
