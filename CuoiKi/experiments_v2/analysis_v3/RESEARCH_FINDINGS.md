# Các kết luận nghiên cứu

## Kết luận từ phép đo

1. **Fusion là cải tiến nhất quán nhất trong lưới compaction.** Cả hai block giữ hướng Fused nhanh hơn Par3 trên 108 cặp, kể cả khi giữ hoặc chỉ khảo sát tập Gap thấp. Hiệu quả so Seq phụ thuộc retention, n và p. Tỷ lệ cao hơn không có nghĩa throughput cố định khi tăng tỷ lệ giữ. [Ghép cặp](tables/matched_ratios.csv) · [Retention](tables/compaction_retention.csv).
2. **Self scalability và vượt Seq là hai câu hỏi khác nhau.** Một kernel có work hoặc chi phí p=1 cao có thể tăng tốc nội tại mà vẫn chậm hơn Seq. Không dùng một đường speedup để trả lời cả hai. Bằng chứng ở TN03 thay đổi theo n và phép baseline. [TN03](PER_EXPERIMENT_ANALYSIS.md) · [Chẩn đoán Amdahl](tables/amdahl_and_saturation.csv).
3. **Độ nhạy B/p là kết quả cần báo.** Chênh giữa hai argmin B hoặc p làm giảm khả năng công bố một cấu hình tối ưu toàn lưới. Tập B chưa bị trội và p gần cực tiểu trong cả hai block hữu ích hơn mặc định chọn median nhỏ nhất. [Block size](tables/block_choice.csv) · [Plateau](tables/scaling_plateau.csv).
4. **Dữ liệu không ủng hộ một khuyến nghị binding chung.** Các so sánh với false đổi hướng ở nhiều tọa độ. Một số cải thiện đủ mạnh trong một điều kiện, nhưng mask guest chưa định danh điều phối host. [Tỷ lệ TN09](tables/matched_ratios.csv).
5. **Độ biến động là một đại lượng nghiên cứu.** Gap/CV không phải guard kỹ thuật. So sánh hai block và thay đổi tập Gap thấp cho thấy các kết luận về kernel thắng và ý nghĩa của nhiều tối ưu phải đặt điều kiện. [Độ nhạy](STABILITY_ANALYSIS.md).
6. **Không phân giải được timing pha TN06 ở biên đã duyệt.** Đủ timer resolution cho M3 là điều kiện cần. H, độ lặp lại và A/A cho thấy thiết kế hiện tại chưa đủ điều kiện. [Chuỗi kiểm chứng](TN06_FINAL_STUDY.md).

## Giải thích cơ chế có hỗ trợ từ nguồn

Fusion loại các pass trung gian và mảng phụ. Offset riêng và double buffer thay đổi số barrier và khối lượng offset. Assembly V5 và no_simd_pragma đều có vector reduction trong build V3, nên không gán mọi chênh lệch cho sự xuất hiện của SIMD. Seq có chuỗi cộng phụ thuộc nhưng ít overhead. Blelloch tuyến tính về work, song còn nhiều mức cây có barrier. Các điểm này giải thích được cơ chế khả dĩ và giúp dự đoán bối cảnh, không đo riêng số cycle trên từng cơ chế. [Nguồn và đối chứng](OPTIMIZATION_ANALYSIS.md) · [So sánh thuật toán](ALGORITHM_COMPARISON.md).

## Những giả thuyết còn mở

Cache locality, chia sẻ tài nguyên giữa vCPU, wake-up theo PASSIVE, thay đổi tần số, placement và tải Windows có thể cùng đóng góp. Dữ liệu V3 thiếu đối chứng native và bộ đếm phần cứng để định lượng riêng. Tỷ lệ 16n/T và copy là hiệu dụng, chưa xác nhận DRAM ceiling. Mẫu trên một máy không đủ để chuyển các khuyến nghị n,p,B sang máy khác. [Threats to validity](THREATS_TO_VALIDITY.md).

## Bằng chứng bổ sung

- Hiệu ứng V5 so Blocked-opt gốc đổi phía 1× khi chuyển từ toàn lưới sang lát Gap/CV. Một lợi thế bảo thủ giữ nguyên. [Phân tích TN05](OPTIMIZATION_ANALYSIS.md) · [Độ nhạy](tables/sensitivity.csv).
- Ở TN07, cùng K có thể ứng với B khác và số luồng có input khác. K giúp giải thích cơ hội đồng bộ nhưng không định lượng chi phí của barrier. [Lưới tile](tables/tn07_tile_work.csv).
- Vùng thắng chắc Seq của Blocked và Blocked-opt phụ thuộc cả n và p. Hai hàng efficiency theo hai baseline cần đưa vào cùng hình khi thảo luận scalability. [Điểm thắng theo n](tables/tn02_strict_win_regions.csv) · [Efficiency](figures/TN03_efficiency.pdf).
