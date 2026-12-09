# Quyết định nghiệm thu Pilot và Full

**Pilot đạt yêu cầu toàn vẹn. Khuyến nghị NO-GO cho Full theo ma trận khóa ở thời điểm bàn giao.** Dữ liệu Pilot đủ để kiểm tra hệ thống đo và khóa lưới. Hai điều kiện còn thiếu là phép xác minh độ ổn định trên p=12/14/16 và bộ chạy đã kiểm chứng khả năng thực thi CSV khóa.

| Điều kiện | Đánh giá | Căn cứ hoặc điều kiện để chuyển GO |
|---|---|---|
| Đủ cấu hình và rep Pilot | Đạt | 206/206 cấu hình, 618/618 rep, không lỗi, timeout hoặc hoãn. |
| Tính đúng và team | Đạt trong lưới Pilot | TN01 đạt 945/945 và 51.940/51.940, mọi cấu hình có đúng output và p quan sát khớp p yêu cầu. Kiểm tra lại đầu mỗi run. |
| Dữ liệu duy nhất | Đạt | Đối chiếu JSON, CSV và journal. Ma trận khóa có đích reuse duy nhất và gọi cùng kernel/điều kiện. |
| RAM, swap và paging | Đạt trong lưới Pilot, có điều kiện ở n lớn | Available 6,77–6,98 GiB, swap và major fault bằng 0. Guard từng cấu hình và cgroup phải được kiểm tra ở thời điểm chạy. |
| Ổn định, đặc biệt p cao | **Chưa đạt để chạy Full khóa** | 43/206 cấu hình có CV>20%, cùng mã V4 có median 23,95/8,21 ms dưới hai nhãn ở p=16. Chưa đo timing p=12/14. Chạy preflight hai block, áp tiêu chí đã khóa trước khi xem kết quả. |
| So sánh ablation | Đạt có giới hạn | Có nhân chứng assembly và ánh xạ alias rõ. Tuyên bố trong phạm vi tác động pragma, layout và chiến lược đồng bộ tương ứng. Lợi ích vector/scalar thuần cần đối chứng riêng. |
| Overhead profiling | Chưa định lượng | Hoãn phần mở rộng TN06 tới khi có đo ghép cặp V5/đo pha và báo được phân tán. |
| Binding vật lý, nhiệt, xung, DRAM | Có giới hạn phạm vi | Kiểm tra được affinity guest. Chưa đo nhiệt độ/xung, thiếu ánh xạ P/E và IMC. Phần bắt buộc dùng kết luận theo vCPU và effective bandwidth. |
| Bộ chạy thực thi CSV khóa | **Chưa đạt để chạy Full khóa** | Lệnh Full hiện tại vẫn đọc lưới cũ. Cần smoke thử reader kiểm SHA-256, chạy duy nhất ID `measure`, tổng hợp alias, giữ nguồn gốc dữ liệu, và kiểm tra resume tránh trùng. |
| Dự toán thời gian | Một phần | 128/1.086 cấu hình có đối chứng Pilot. Dành cửa sổ thực thi dài hơn sau khi đo hiệu chỉnh đại diện n lớn. |

Sau khi preflight và bộ chạy qua kiểm tra, đề xuất GO cho phần bắt buộc 869 cấu hình. Chỉ GO phần mở rộng sau khi đạt các điều kiện tương ứng về RAM, phép đo ghép cặp và phạm vi diễn giải. Run Full `20261208T181234Z-full-07bc228b` đã có trạng thái complete theo lưới cũ. Báo cáo này chỉ dùng trạng thái đó để xác định hồ sơ hiện có. Các file của Pilot và run Full cũ được giữ nguyên. [Kịch bản khóa](EXPERIMENT_PLAN_FINAL.md) · [Dự trù](FULL_RUN_ESTIMATE.md)
