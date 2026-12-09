# Tóm tắt kết quả V3

**Chốt dữ liệu WSL2 tại Combined `20261209T021743Z-v3-combined-c26893a2`.** Kiểm toán đủ 1.071 nguồn, 2.142 block, 21.420 rep, 1.423 yêu cầu logic, 352 alias. TN01 đạt hai suite. 200 nguồn vượt Gap 25% và vẫn nằm trong tập chính. [Kiểm toán](DATA_INTEGRITY_AUDIT.md).

**Bằng chứng hiệu năng mạnh nhất nằm ở compaction.** Fused thắng Par3 ở cả hai median block tại 108/108 tọa độ, với 76/108 đạt tiêu chí chắc. Median của các tỷ lệ pooled là 2,00×. Lợi thế không đồng nghĩa luôn vượt Seq, nhất là khi chi phí team chi phối ở n nhỏ. [So sánh và độ nhạy](tables/sensitivity.csv).

**Tăng luồng và chọn B cần điều kiện theo tọa độ.** TN03 có 100/200 cấu hình p>1 dưới self p=1 theo pooled. TN07 có 17 B khác mặc định nhanh chắc hơn và 40 chậm chắc trong 165 so sánh ngoài mặc định. Argmin B và p không cố định giữa hai block. [Amplification theo p](tables/amdahl_and_saturation.csv) · [Tập B](tables/block_choice.csv).

**Giá trị khoa học của TN06 là xác định giới hạn phép đo.** Hai nhóm M3 qua độ phân giải nhưng mức can thiệp chưa đủ ổn định. A/A dừng sớm 1/6 phiên vì cả ba ứng viên trượt ngưỡng P90. 15 cấu hình chính thức chưa đo. Không đưa tỷ trọng pha vào kết luận. [TN06](TN06_FINAL_STUDY.md).

Tập kết quả đã phân tích không làm đổi inventory 8.635 file của Combined. Bản báo cáo cuối kỳ được giữ nguyên để cập nhật ở một bước riêng. [Biên nhận SHA-256](tables/preservation.json) · [Kế hoạch cập nhật](REPORT_UPDATE_PLAN.md).

Tỷ lệ pooled Fused/Par3 trải từ 1,198× đến 3,321× (median 1,999×). Khi đổi sang Seq, Fused thắng chắc 30/108 và Par3 thắng chắc 8/108. Có 871/1.071 nguồn đạt Gap và 772/1.071 đạt cả Gap/CV. [Heatmap](figures/TN10_fused_par3_heatmap.pdf) · [Kết quả cuối và mẫu số](FINAL_RESULTS_SUMMARY.md).
