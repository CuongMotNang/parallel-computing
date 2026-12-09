# Tiêu chí nghiệm thu đề xuất

GO của pilot chỉ cho phép đề xuất mở rộng kiểm chứng. TN06 chính thức cần quyết định riêng sau khi phương pháp được kiểm chứng trên phạm vi định diễn giải.

| Kiểm tra | Tiêu chí |
|---|---|
| Tính toàn vẹn | 80/80 đơn vị và 800 rep. Kiểm tra manifest, hash binary, source, CSV, stdout, env, output, team, affinity, bộ nhớ, paging và timeout |
| Độ lặp lại wall-time | M0, M2, M3, M4 có CV mỗi block ≤20%, Gap hai block trong mỗi phiên ≤25%, Gap của cùng block giữa hai phiên ≤25% |
| Mức can thiệp ứng viên | M2 và M3 đều có 0≤H≤5% trong cả bốn block tại từng tọa độ. Chênh H lớn nhất ≤10 điểm phần trăm |
| Đối chứng M4 | Mọi block có `abs(H)≤5%` so với M0. M4 trả giá trị giả nên có thể nhanh hơn. Điều kiện H không âm của phương pháp đo thực giữ nguyên |
| Độ phân giải | Median của mean từng pha mỗi block ≥20 lần max giữa tick danh nghĩa và P99 chênh hai lần đọc liên tiếp đo cùng p trong phiên |
| Tính nhất quán của pha | Timestamp cùng thread hữu hạn, theo thứ tự, đủ khóa và parity. Tổng khoảng thuộc cùng thread không vượt wall-time kernel trong dung sai tick. Các pha M1 cũng kiểm tra tổng trong elapsed của thread |
| Độ lặp lại pha | Mỗi pha M2 và M3 có CV của 10 mean theo rep ≤20%. Gap bốn median pha ≤25%. Chênh tỷ trọng pha nhiều nhất 5 điểm phần trăm |
| Ảnh hưởng vùng tile | Trong mỗi block và pha M2/M3, Gap giữa median rep lấy tile chẵn và median rep lấy tile lẻ ≤25%. Đây là kiểm tra nhạy với tập tile và vị trí rep |
| Kiểm tra chéo | Trong mỗi block, các nhóm trước scan và scan của M2/M3 có Gap median ≤15% và chênh tỷ trọng ≤5 điểm phần trăm |

Các ngưỡng 5%, 15%, 5 điểm phần trăm và hệ số 20 đã được duyệt cho `review01`. Ngưỡng 5% đặt giới hạn cho sai lệch wall-time quan sát được. Ngưỡng pha và kiểm tra hai mật độ timer bổ sung bằng chứng vì wall-time gần nhau vẫn có thể che sự dịch chuyển giữa pha. H không âm, Gap 25%, CV 20% và drift 10 điểm phần trăm giữ tiêu chuẩn trước. Khoảng giới hạn 5% thực tế còn làm biên độ drift chặt hơn.

Kiểm tra chéo dùng median block của mean theo rep. Nhóm trước scan của M2 được cộng ở từng record tile/thread trước khi lấy mean. Tỷ trọng nhóm tính từ hai median nhóm của mỗi phương pháp. Báo lỗi độ phân giải theo pha và báo `abs(H)` của M2/M3 để chẩn đoán. Điều kiện H có dấu trong bảng vẫn áp dụng.

M1 là đối chứng lịch sử, ghi đầy đủ thống kê và cờ kỹ thuật. M1 có thể trượt tiêu chí chất lượng mà pilot vẫn dùng được cho so sánh phương pháp. Một tọa độ GO khi M0 và M4 qua các gate tương ứng và cả M2/M3 qua gate pha, wall-time và kiểm tra chéo. Pilot chỉ GO khi cả bốn tọa độ đạt ở cả hai phiên. Khi đó chọn trước M2 cho vòng kiểm chứng tiếp vì nó giữ bốn pha, với M3 làm kiểm tra chéo. M3 được giữ như bằng chứng nếu M2 thất bại, nhưng kết quả đó chỉ đủ để đề xuất một kế hoạch mới. Các ngưỡng là quy tắc thực nghiệm, không phải kiểm định tương đương hay bảo đảm nhân quả.

Giữ dữ liệu hợp lệ kể cả khi NO-GO. Kết luận chỉ áp dụng cho thời gian tường của nhóm thread/tile theo thiết kế. Barrier gồm chờ và hành vi runtime. Không tính tỷ trọng toàn bộ wall-time kernel bằng tổng thread-time hoặc trừ overhead bình quân. Không suy rộng từ bốn tọa độ của pilot sang 15 cấu hình TN06.
