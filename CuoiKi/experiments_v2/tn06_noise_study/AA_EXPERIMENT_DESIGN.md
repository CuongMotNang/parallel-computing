# Thiết kế A/A cho nhiễu benchmark

A và B là hai nhãn của cùng một hàm V5 M0. Hai nhãn dùng cùng compiler, binary, đầu vào, n/p/B và OpenMP policy. Tỷ lệ luôn là B/A theo nhãn, kể cả khi B chạy trước. Ghép cặp bắt buộc giữ cùng tọa độ, phiên và block.

| Thiết kế | Process và thứ tự | K lần gọi trong một cửa sổ | Đại lượng và giới hạn |
|---|---|---:|---|
| D0 | Mỗi nhãn là process mới, hai process của một cặp liền nhau. Cân bằng AB/BA từng block | 1 | Dao động giữa process mới sau warm-up. Bao gồm thay đổi layout, first-touch và OpenMP team lúc khởi động |
| D1 | Cùng process. Cả 12 cửa sổ nhãn đầu rồi cả 12 cửa sổ nhãn sau, ghép cùng chỉ số. Đảo nhãn đầu ở block 2 | 1 | Bỏ khác biệt process trong cặp, vẫn nhạy với drift thứ tự giữa hai nửa. Hiệu ứng thứ tự và block có thể lẫn nhau |
| D2 | Cùng process. A/B hoặc B/A liền nhau trong từng cặp, mỗi block có sáu cặp mỗi thứ tự | 1 | Định lượng thay đổi trong một cặp ngắn, còn ảnh hưởng trạng thái do lần chạy trước |
| D3 | D2 với thời gian cả chuỗi lặp | 8 | Giảm tỷ lệ chi phí timer ngoài và có thể trung hòa một số gián đoạn ngắn. Cùng mảng được tái sử dụng giữa các lời gọi |
| D4 | D2 với thời gian cả chuỗi lặp | 32 | Cửa sổ dài nhất. Thay đổi trạng thái cache/team có thể rõ hơn |

Mỗi process có hai lời gọi M0 warm-up sau first-touch. Với D0, timing bắt đầu sau hai warm-up của chính process đó. D1–D4 dùng chung hai warm-up cho process ghép cặp. Điều này giữ đúng giả thuyết so sánh và cũng làm khác tuổi của OpenMP team và trạng thái cache. Mỗi lần gọi V5 vẫn mở/đóng parallel region như bản gốc. Batching đặt đồng hồ ngoài chuỗi K lời gọi và chia tổng wall-time cho K để trình bày. Các lời gọi trong một batch dùng lại cùng in/out, cùng seed 2026. Không xóa cache giữa nhãn hoặc giữa lần gọi. Không suy ra per-call mẫu độc lập từ một batch.

Giữ bốn tọa độ n=2²⁰,2²³ × p=4,16, B=32768. Sáu phiên trên ba ngày UTC đã định cấu trúc trước, hai phiên mỗi ngày, cách phiên trước ít nhất 30 phút tính từ lúc hoàn tất. Mỗi phiên có hai block, mỗi block có 20 hàng chạy theo hoán vị riêng giữa tọa độ và thiết kế. Với D0/D2–D4, AB/BA cân bằng và thứ tự các cặp được xáo trộn từ seed. D1 đảo thứ tự giữa hai block. Mỗi hàng chứa 12 cặp. [Ma trận CSV](EXPERIMENT_MATRIX.csv).

Toàn ma trận gồm 240 hàng, 2.880 cặp, 5.760 cửa sổ đo, 1.344 process và 2.688 lời gọi warm-up. Có 49.536 lời gọi kernel nằm trong các cửa sổ đo. Seed lịch là 2026121100 + 10 × số phiên + số block. Thứ tự có thể dựng lại chính xác từ CSV và runner. Tất cả đo serial theo thứ tự của ma trận.

So D0 với D1 giúp khảo sát process mới cùng những thay đổi warm-up đi kèm. So D1 với D2 giúp phát hiện drift hoặc hiệu ứng vị trí do xen kẽ. So D2 với D3/D4 giữ cách ghép và đổi K. Báo thời lượng cửa sổ, median per-call, vị trí trong process, hướng AB/BA, mức dao động đầu/cuối, context switches, guest affinity và tải host. Các hiệu giữa thiết kế mô tả kết quả tổng hợp, vì nhiều cơ chế có thể đổi cùng lúc. D3/D4 còn phải qua kiểm tra per-call time so với D2 trước khi được cân nhắc.

Sau mỗi phiên hoàn chỉnh, xét các điều kiện bắt buộc của từng phiên để xem D2, D3 và D4 còn khả năng đạt hay không. Nếu vẫn còn ứng viên, các phiên tiếp theo vẫn chạy đủ D0–D4 tại mọi tọa độ theo đúng CSV. Nếu cả ba ứng viên đã vi phạm, dừng với trạng thái `EARLY_STOP_FUTILITY` khi ma trận chưa đủ sáu phiên. [Điều kiện và trạng thái](ACCEPTANCE_CRITERIA.md).
