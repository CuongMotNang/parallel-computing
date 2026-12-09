# Giới hạn hiệu lực của kết quả

| Loại | Bằng chứng và giới hạn | Cách trình bày |
|---|---|---|
| Nội tại, thời gian | Hai lịch ngẫu nhiên và snapshot giúp giảm lệch thứ tự. Hai block serial cùng phiên vẫn chịu thay đổi nhiệt độ, xung, host có thể theo thời gian | So cùng block, báo drift và không ghép rep giữa attempt |
| Nội tại, nguyên nhân | Padding, tiling, offset và đệm kép có thể đổi codegen lẫn hành vi bộ nhớ. Ablation là thay đổi source ở một nền cụ thể | Phân biệt đo tỷ lệ và suy luận từ source/assembly |
| Đo lường | OMP timer đo wall-time. Allocation scratch omp_scan của GCC nằm trong scope, các khu vực khác setup ngoài timer | Ghi timing scope và tránh quy thành runtime API thuần |
| Giá trị cấu trúc | 16n/T là throughput quy đổi, mô hình 24n là lưu lượng logic. Thiếu hardware counters để xác minh DRAM/cache | Bảng riêng và không dùng như giới hạn băng thông tuyệt đối |
| Suy luận thống kê | 20 rep có cấu trúc nhóm theo process, alias cùng mẫu. Nhiều nhóm kích thước/thuật toán không có trọng số quần thể | Hai block, IQR, quy tắc bảo thủ, tập nhạy Gap/CV ghi mẫu số |
| Cỡ mẫu chọn lọc | Điểm nhanh nhất/B tốt nhất pooled là order statistic, tập Gap thấp được chọn sau đo | Báo cả hai block, tập chưa bị trội và thất bại |
| Dữ liệu đầu vào | int64, seed 2026, phân bố cụ thể, tỷ lệ giữ cố định, n phần lớn số mũ hai. In/out first touch cùng thiết kế | Kết luận chỉ cho miền đã thử, không suy sang dữ liệu skew/NUMA/kiểu khác |
| Ngoại tại | i5-12500H/WSL2, GCC 15.2, PASSIVE/spread. Mask guest không chỉ danh core vật lý. Thiếu Linux native đối chứng | Gắn điều kiện chạy cùng mọi bảng chính |
| TN06 và dừng sớm | Noise Study đủ phiên 1, trượt điều kiện bắt buộc. Không có 6 phiên hoặc CI theo ngày | Báo EARLY_STOP_FUTILITY theo scope, không ước lượng thời gian pha chính thức |

Theo lý thuyết Roofline, hiệu năng bị chi phối bởi năng lực tính toán và vận chuyển dữ liệu tùy mức cường độ tính toán. Dữ liệu scan này đủ để mô tả throughput hiệu dụng và các giả thuyết locality, chưa xác định roofline DRAM bằng counter. [Roofline](https://doi.org/10.1145/1498765.1498785) · [Bảng bandwidth](tables/bandwidth.csv).

RAM guard và paging được xác minh trên tất cả các đơn vị lưu. Chúng loại một số giải thích kỹ thuật khi tái đọc hồ sơ, nhưng không giúp xác định cache, xung hay preemption là nguyên nhân còn lại. Telemetry ở cấp phiên ghi cả tải của benchmark và sampler, độ phân giải ở cấp ms/s không phù hợp để quy kết từng rep ngắn. [Audit process và host](tables/audit.json).

Đối với TN10, retention đồng thời thay đổi số lần ghi và mẫu dữ liệu của điều kiện lọc. Vì thiếu bộ đếm nhánh và cache, dữ liệu không nhận diện riêng chi phí branch prediction hay lượng DRAM. Đối với TN07, B thay đổi cả số tile, vùng dữ liệu đọc lại và occupancy. Số lần đồng bộ theo source không định danh chi phí mỗi lần. [Mô hình truy cập và giới hạn](ALGORITHM_COMPARISON.md) · [Kết quả TN07/TN10](PER_EXPERIMENT_ANALYSIS.md).
