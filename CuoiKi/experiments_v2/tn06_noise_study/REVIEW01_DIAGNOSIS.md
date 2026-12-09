# Chẩn đoán kết quả TN06 review01

Review01 NO-GO tại cả bốn tọa độ dù 80 process và 800 rep qua kiểm tra kỹ thuật. Dữ liệu chỉ cho biết sai khác giữa các process đã quan sát. So A/A cân bằng là bước cần để tách mức dao động của phép đo khỏi hiệu ứng khi đổi phương pháp. Kiểm tra đã xác minh 360 SHA-256 và tính lại median của từng process từ raw. Bốn CSV có 80 dòng wall-time, 96 dòng pha, 32 dòng so nhóm và 124 dòng điều kiện. [Kết quả review01](../tn06_redesign/evidence/pilot-review01/TN06_REVIEW01_RESULTS.md) · [Đối chiếu máy đọc](evidence/review01-diagnosis.json).

| Phương pháp | Khoảng H | CV lớn nhất | Gap trong phiên lớn nhất | Block trong dải H 0–5% |
|---|---:|---:|---:|---:|
| M0 | 0% theo định nghĩa | 31,21% | 46,11% | Mốc baseline |
| M1 | −25,79% đến +93,87% | 30,90% | 63,04% | 2/16 |
| M2 | −15,93% đến +26,36% | 43,59% | 79,62% | 5/16 |
| M3 | −29,20% đến +49,37% | 26,55% | 44,38% | 5/16 |
| M4 | −26,55% đến +86,22% | 26,20% | 46,04% | Dải đối chứng abs(H) khác |

M0 chỉ đạt quy tắc lặp lại tại hai tọa độ p=16. H của M4 còn chứa nhánh, target call, ghi mẫu và khác biệt mã máy với M0, ngoài biến động theo thời điểm. Khoảng H rộng của M4 không thể dùng trực tiếp làm khoảng nhiễu của M0. M2 offset đạt độ phân giải 0/16. M3 pre-scan và scan đạt 16/16 mỗi nhóm. Trong so sánh nhóm M2/M3, pre-scan đạt 12/16 và scan đạt 11/16. Chênh tỷ trọng nhóm tối đa 4,12 điểm phần trăm, nên các trường hợp không khớp đến từ ngưỡng Gap median nhóm. Có thể phân giải bằng đồng hồ và vẫn thiếu độ ổn định hoặc giới hạn can thiệp.

Ghép mô tả các rep M0 liền nhau (0,1), (2,3)… trong từng process để ước lượng sơ bộ biến động trong cùng process. Mỗi tọa độ có 20 cặp từ bốn process. Tỷ lệ dùng rep đến sau chia rep đến trước rồi trừ 1. Đây là phân tích hậu nghiệm với thứ tự cố định và các cặp cùng process có tương quan. Các con số chỉ giúp chọn thiết kế cần kiểm tra, chưa là kết quả A/A chính thức.

| Tọa độ | Median M0 từng block, khoảng ms | P90 độ lệch tuyệt đối của rep liền nhau |
|---|---:|---:|
| 2²⁰, p=4 | 0,529–0,773 | 62,47% |
| 2²⁰, p=16 | 0,979–1,173 | 29,28% |
| 2²³, p=4 | 6,826–9,388 | 14,67% |
| 2²³, p=16 | 6,453–7,239 | 7,93% |

Các cặp liền nhau ở n lớn có biên nhỏ hơn trong tập dữ liệu này. Kích thước dữ liệu đồng thời đổi thời lượng, working set và số tile, nên chưa kết luận tăng thời lượng là nguyên nhân. Một thiết kế A/A trên cùng n/p/B với K cố định sẽ kiểm tra batching mà vẫn cho thấy per-call time có dịch chuyển hay không. Team, runtime, cache và hoạt động host cần lưu cùng dữ liệu để giải thích các chênh lệch quan sát được.
