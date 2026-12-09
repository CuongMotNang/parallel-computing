# Biên bản review phân tích Combined V3

Run `20261209T021743Z-v3-combined-c26893a2`. Đủ dữ liệu cho toàn bộ phép so sánh đã định nghĩa trong phạm vi Combined. [Kiểm toán độc lập](tables/final_review_checks.json) · [Biên nhận bảo toàn](tables/preservation.json).

| Phạm vi | Số lượng đã kiểm tra |
| --- | --- |
| Nguồn độc lập | 1.071 |
| Measurement block | 2.142 |
| Repetition | 21.420 |
| Cấu hình logic | 1.423 |
| Alias | 352 |
| Nguồn Gap >25% | 200 |
| Hàng tỷ lệ kiểm tra lại từ raw | 2.229 |
| Baseline thiếu | 0 |

## Đối chiếu các kết luận

| Hạng mục | Kết quả và cách kiểm tra |
| --- | --- |
| TN01 | Correctness không ghép vào bảng timing. Kết quả hai suite và commit snapshot lưu trong [audit](tables/audit.json). |
| TN02–TN04 | Khớp self p=1, Seq p=1 hoặc weak cùng lượng việc/thread. Công bố miền thắng tại điểm đã đo, chỉ ra suy giảm và plateau theo hai block. [Scalability](ALGORITHM_COMPARISON.md) |
| TN05 | Tách bước liền kề, leave-one-out và kernel gốc. V4 và ablation đệm kép dùng chung nguồn. Assembly xác nhận bỏ pragma vẫn có vector code. [Phân tích tối ưu](OPTIMIZATION_ANALYSIS.md) |
| TN06 | Chưa nghiệm thu. Chi tiết và giới hạn của kiểm chứng nằm trong [hồ sơ riêng](TN06_FINAL_STUDY.md). |
| TN07 | Các tỷ lệ dùng cùng n,p với B mặc định. 495 hàng self legacy lệch B đã được gắn cờ và loại khỏi tập phân tích. [Tile và timing](tables/tn07_tile_work.csv) |
| TN08–TN09 | Copy dùng cùng n,p; binding giữ các chiều khác cố định. Effective GB/s và mask guest mô tả đúng phạm vi đo. [Bảng băng thông](tables/bandwidth.csv) · [Baseline theo TN](tables/final_baseline_audit.csv) |
| TN10 | Fused/Par3 giữ hướng ở 108/108, 76 thắng chắc. Fused và Par3 có đối chiếu Seq riêng; lưới lưu cả thời gian tuyệt đối. [Heatmap](figures/TN10_fused_par3_heatmap.pdf) · [Giá trị và attempt](tables/tn10_fused_par3_grid.csv) |

## Kết luận review

Kết quả chính giữ toàn bộ nguồn hợp lệ. IQR, đối chiếu hai block và lát Gap/CV bổ sung góc nhìn về độ nhạy. Mỗi tỷ lệ khớp Run ID và baseline. Các nhận định về cơ chế cache, branch prediction, chi phí đồng bộ và DRAM giới hạn theo loại bằng chứng đã thu. [Hạn chế](THREATS_TO_VALIDITY.md) · [Checklist](FINAL_ACCEPTANCE_CHECKLIST.md).
