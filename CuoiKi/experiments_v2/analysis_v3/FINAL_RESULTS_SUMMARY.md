# Kết quả cuối của Combined V3

| Câu hỏi | Kết quả trong phạm vi đo |
| --- | --- |
| Fusion cải thiện compaction bao nhiêu? | Fused nhanh hơn Par3 trong cả hai block tại 108/108. Có 76/108 thắng chắc. Pooled median theo tọa độ 1,999×, min–max 1,198–3,321×, IQR 0,922×. [Lưới và thống kê nhóm](tables/tn10_fused_par3_groups.csv) |
| Có vượt Seq không? | Fused 30/108 thắng chắc và Par3 8/108. Cần đọc tốc độ tương đối cùng thời gian tuyệt đối theo retention. [So Seq](tables/tn10_absolute_vs_seq.csv) |
| Tối ưu nào có bằng chứng rõ? | Ablation private offsets 1,436× và 6/9 thắng chắc; double buffer 1,490× và 3/9 thắng chắc. V5 so Blocked-opt gốc có median 0,971× và một lợi thế chắc. [Các đối chứng](OPTIMIZATION_ANALYSIS.md) |
| Tăng p tới đâu? | Điểm gần min cả hai block thay đổi theo thuật toán. Tại n=2^26, p nhỏ nhất trong 5% cực tiểu từ 4 đến 12. Weak throughput scaling dùng p×weak efficiency. [Scalability](ALGORITHM_COMPARISON.md) |
| B có giá trị tối ưu chung? | 17/165 lợi thế chắc và 40/165 chậm chắc so B mặc định. K phản ánh số lần barrier explicit theo source. Việc đổi B cũng đổi locality và số thread có input. [TN07](PER_EXPERIMENT_ANALYSIS.md) |
| Độ ổn định có đổi thông điệp chính? | 81,33% nguồn đạt Gap, 72,08% đạt cả Gap/CV. Giữ dữ liệu đầy đủ, và dùng lát độ nhạy để xác nhận Fused/Par3 giữ hướng nhưng kết luận phổ quát về V5 chưa được hỗ trợ. [Giải thích và mẫu số](STABILITY_ANALYSIS.md) |
| TN06 thuộc phạm vi nào? | Chưa nghiệm thu và chỉ ghi nhận trong phạm vi/hạn chế của báo cáo chính. [Hồ sơ riêng](TN06_FINAL_STUDY.md) |
