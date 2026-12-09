# Tiêu chí đề xuất cho nhiễu A/A và can thiệp M3

## A/A

Mỗi tọa độ và thiết kế có đủ 144 cặp qua sáu phiên. Kiểm tra build, hashes, thứ tự, 12 AB và 12 BA mỗi phiên, đủ số lần gọi, output so với tổng tiền tố tuần tự, team, affinity, guard RAM/cgroup và không có paging. Một lỗi kỹ thuật làm dừng phiên và không đánh giá GO trên ma trận thiếu. Không retry để cải thiện kết quả khoa học.

| Điều kiện | Ngưỡng đã đề xuất trước đo |
|---|---|
| Sai lệch A/A trung tâm | CI t 95% tính trên ba ngày nằm trọn trong [−1,25%, +1,25%] |
| Độ phân giải của CI | Nửa bề rộng trên thang log ≤ log(1,01) |
| Độ lặp lại theo phiên | Trị tuyệt đối của trung tâm từng phiên ≤2,5% |
| Hiệu ứng thứ tự | Chênh giữa tỷ lệ median AB và BA ≤2,5 điểm phần trăm ở từng phiên |
| Dao động cấp cặp | P90 của abs(B/A−1) ≤5% trong từng phiên |
| Tương thích batching | Median per-call D3/D4 so D2 cùng tọa độ và phiên lệch tuyệt đối ≤10% ở mọi phiên |

Ngưỡng 1,25% đặt giới hạn nhiễu nền bằng một phần tư biên hiệu ứng 5%; chú ý giới hạn này khác ngưỡng overhead công cụ. Ngưỡng 2,5% ngăn dao động hướng/phiên chi phối khi trung tâm chung nhỏ. Đuôi 5% kiểm soát tỷ lệ cặp thô vượt cỡ hiệu ứng cần nghiên cứu trong dữ liệu quan sát. Ngưỡng 10% phát hiện dịch chuyển per-call rõ khi tăng K. D3/D4 qua ngưỡng này vẫn chỉ đại diện cho batch K tương ứng, vì chưa xác định trạng thái cache tương đương.

Chọn trước thứ tự ưu tiên D2, D3, D4, và chỉ chọn thiết kế đạt tại cả bốn tọa độ. D0/D1 giúp chẩn đoán nguyên nhân và không tự mở kiểm chứng M3. Nếu khoảng bất định cắt biên, tiêu chí thiếu độ phân giải hoặc nhiễu cặp cao thì giữ NO-GO cho bước mở rộng, dù trung tâm A/A gần 0. Không chọn riêng K tốt nhất cho từng điểm sau khi xem dữ liệu.

## Checkpoint và dừng sớm

Trên mỗi phiên hoàn chỉnh, D2–D4 phải đạt trị tuyệt đối trung tâm ≤2,5%, chênh thứ tự AB/BA ≤2,5 điểm phần trăm và P90 tuyệt đối ≤5%. D3/D4 còn phải giữ trị tuyệt đối của chênh per-call so với D2 ≤10%. So giới hạn trên giá trị đầy đủ, với dung sai tối đa vài đơn vị làm tròn dấu phẩy động tại ranh giới. Một vi phạm ở bất kỳ tọa độ hoặc phiên nào loại ứng viên khỏi khả năng GO của chiến dịch này. Báo cáo giữ lại các vi phạm kể cả khi những phiên sau cho kết quả tốt hơn.

| Trạng thái | Điều kiện |
|---|---|
| `CONTINUE` | Chưa đủ sáu phiên, ít nhất một ứng viên còn khả năng GO. Chạy tiếp nguyên ma trận |
| `EARLY_STOP_FUTILITY` | Chưa đủ sáu phiên, cả ba ứng viên đã vi phạm. Báo số phiên và dữ liệu đã có, giữ trạng thái ma trận chưa đủ |
| `COMPLETE_GO` | Đủ sáu phiên và toàn bộ dữ liệu hợp lệ. Có ứng viên thỏa tất cả gate A/A, gồm CI t chính thức |
| `COMPLETE_NO_GO` | Đủ sáu phiên và toàn bộ dữ liệu hợp lệ. Không có ứng viên thỏa tất cả gate |

Các checkpoint chưa đủ sáu phiên không tính hoặc dùng CI t để loại ứng viên. Lỗi kỹ thuật hay phiên chưa hoàn chỉnh không được diễn giải thành dừng do futility.

## Giao thức M3 tiếp theo, chỉ sau khi A/A đạt

1. Đạt toàn bộ guard kỹ thuật của A/A. Dùng cùng giao thức phần cứng, K và cặp trong process đã được chọn. Mỗi cửa sổ trả đúng TEAM, đủ khóa, thời gian dương hữu hạn. M3 có đủ các mốc thỏa thứ tự cùng thread, không chồng lấn giữa tile và không vượt wall-time cửa sổ khi cộng khoảng cùng thread. Giữ số đo ở mọi tọa độ.
2. Với M3/M0, H của trung tâm ở mỗi phiên nằm trong [0%, 5%]. Toàn CI 95% trên ba trung tâm ngày nằm trong [−5%, +5%], với cận trên ≤5%. H âm theo phiên vẫn làm trượt giới hạn có dấu. Báo cả CI và từng trung tâm, không dùng kết quả thiếu khác biệt để tuyên bố tương đương.
3. Với M3-sham/M0, toàn CI nằm trong [−5%, +5%], abs(H) từng phiên ≤5%. Với cả hai tương phản, giữ chênh theo thứ tự ≤2,5 điểm phần trăm mỗi phiên, CV wall-time của từng nhãn mỗi block ≤20%, Gap median wall-time của từng nhãn hai block trong phiên và theo cùng block qua các phiên ≤25%. Dùng Gap trên các trị số wall-time dương.
4. Mỗi nhóm M3 có median block ≥20 × max(tick danh nghĩa, P99 chênh hai lần đọc timer tại cùng p/phiên). CV theo các mean của cửa sổ trong từng block ≤20%, Gap lớn nhất giữa mọi median block của cùng tọa độ/pha ≤25%, tỷ trọng lệch tối đa 5 điểm phần trăm. Median các cửa sổ có các lần gọi lấy tile chẵn và lẻ cần kiểm tra riêng ở mức call để tránh một batch K chẵn có thể che mất lệch parity. Gap giữa hai median parity của từng block ≤25%. Báo cả hai pha và các điều kiện trượt.
5. Giữ tất cả rep hợp lệ, kết luận kỹ thuật có phạm vi. Các bounds là đề xuất cho tọa độ kiểm chứng. Không suy từ bốn tọa độ ra cả 15 cấu hình. Việc mở phạm vi chính thức cần quyết định riêng, cùng giao thức và ngân sách được duyệt.

Điều kiện A/A và M3 đánh giá khả năng phân giải và biên can thiệp bằng đại lượng dương được định trước. Khoảng bất định rộng hay chứa ngưỡng trong trường hợp không đạt nghĩa là bằng chứng chưa đủ cho kết luận 5%, kể cả khi một số block có H đẹp. Chênh lệch M3/sham hay M2/M3 có thể cung cấp chẩn đoán, không thay các gate.
