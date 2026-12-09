# Các phương pháp đo V5

M0 và M1 gọi đúng các hàm từ snapshot Combined. M2, M3 và M4 dùng một worker thử nghiệm với đúng cấu trúc tính tổng đoạn con, barrier, offset riêng và scan trong mỗi tile. Chính driver chung đặt hai dấu thời gian ngoài kernel cho cả năm phương pháp.

| Phương pháp | Cơ chế và đại lượng | Độ phân giải và chi phí | Nguy cơ sai lệch |
|---|---|---|---|
| M0 | V5 nguyên gốc, đo thời gian tường toàn kernel | Hai lần đọc timer ở driver, một giá trị mỗi rep | Không quan sát được các pha. Độ lệch giữa process và block vẫn có thể cao |
| M1 | Instrumentation V3, năm mốc mỗi tile và hai mốc elapsed mỗi thread | Bốn tổng pha/thread/rep, timer trên mọi tile | Đọc timer sát barrier, cập nhật counter trong vòng lặp, codegen khác V5 |
| M2 | Đọc năm mốc ở tile có parity bằng parity của rep. Ghi các mốc gốc cuối tile và tính hiệu sau chạy | Reduce, barrier, offset, scan ở từng tile/thread được chọn. Ở pilot có một nửa số tile được đo trong mỗi rep | Nhánh chọn mẫu ở mọi tile, call gián tiếp, ghi record, biến động theo vị trí tile. Các thread chọn cùng tile nên có thể cùng dịch thời điểm tới barrier |
| M3 | Cùng tập tile với M2, đo đầu tile, trước scan và sau scan | Hai khoảng lớn. Phần trước scan gồm reduce, barrier và offset. Ba lần đọc mỗi tile lấy mẫu | Độ phân giải theo pha thấp hơn. Phù hợp để kiểm tra xem hai timer sát barrier trong M2 có dịch chuyển thời gian quan sát không |
| M4 | Worker và đường fine của M2, cùng lịch tile và vị trí ghi. Đổi đích call sang hàm trả hằng số qua con trỏ, biên dịch riêng, không LTO | Chỉ wall-time kernel. Giữ số lời gọi gián tiếp và ghi record như M2 | Sai khác M2/M4 còn gồm đích call và tương tác runtime. M4/M0 gồm chi phí cấu trúc sampling và codegen. Hai hiệu không phải các thành phần cộng độc lập |

Với (k=\lceil n/(Bp)\rceil), (m) là số tile chẵn hoặc lẻ được chọn trong rep. Số lần đọc clock bên trong kernel là 0, (5k+2), (5m), (3m), 0 theo thứ tự M0–M4. M4 vẫn chạy (5m) lời gọi giả. So với M1 ở n=2²⁰, p=4, M2/M3 đọc 20/12 lần mỗi thread. Với p=16, số lần tương ứng 5/3. Giữ dữ liệu từng tile để phát hiện khác biệt vùng đầu/cuối. Parity luân phiên cho mỗi vị trí bao phủ năm rep mỗi block tại các tọa độ pilot.

Mốc là thời gian tường cùng thread. Tỷ trọng chỉ mô tả các khoảng đã lấy mẫu và không thể ghép timestamp giữa các thread thành đường găng toàn kernel. Tick danh nghĩa khác chi phí đọc thực. Pilot đo phân phối hai lần đọc liên tiếp ở từng p và áp dụng ngưỡng độ phân giải của từng pha. Các pha rất ngắn như offset có thể trượt ngưỡng dù tổng thời gian kernel đạt. [OpenMP `omp_get_wtime`](https://www.openmp.org/spec-html/6.0/openmpsu249.html) · [OpenMP `omp_get_wtick`](https://openmp.org/spec-html/5.2/openmpsu204.html).

Mỗi record chiếm một cache line được căn hàng để worker không chia sẻ line khi ghi timestamp. M2 và M3 vẫn có thể cùng lệch bởi codegen, ghi record hoặc do tile không được đo ngay trước tile được đo. Việc đối chiếu parity và M4 giúp phát hiện một số sai lệch, chưa quan sát trực tiếp các pha của M0. Ngưỡng wall-time và kiểm tra chéo cung cấp bằng chứng giới hạn trong phạm vi pilot. Nếu hai nhóm lớn khớp nhưng offset riêng thiếu độ phân giải, số offset vẫn chưa đủ để kết luận định lượng. [Tiêu chí đề xuất](ACCEPTANCE_CRITERIA.md).
