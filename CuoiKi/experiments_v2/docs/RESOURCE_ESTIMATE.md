# Ước tính tài nguyên

## RAM

Đơn vị GiB = 2^30 byte. Bộ đo v2 dùng in/out tách rời, cấp scratch theo kernel và kiểm tra tham chiếu bằng vòng tuần tự ngoài vùng đo. Dự trù dưới đây là phần mảng chính còn sống đồng thời, trước allocator, team, stack và phần dư hệ thống.

| Nhóm | Bộ nhớ mảng chính | n=2^26 | n=2^27 |
|---|---:|---:|---:|
| Seq, Blocked, Blocked-opt, Copy, ablation, profiling, Compaction Seq/Fused | 16n | 1 GiB | 2 GiB |
| Hillis–Steele | 24n | 1,5 GiB | 3 GiB |
| Blelloch | 16n + 8 × next_pow2(n) | 1,5 GiB | 3 GiB |
| OpenMP Scan GCC 15.2 | 16n + 8n scratch | ≈1,5 GiB | ≈3 GiB |
| Compaction Par3 | 32n | 2 GiB | 4 GiB nếu mở rộng lưới |

Par3 trong ma trận chỉ tới 2^26. Mức cao nhất trong ma trận chính thức là 3 GiB. Guard cộng 768 MiB, tức ngưỡng cao nhất 3,75 GiB RAM khả dụng. WSL quan sát khoảng 7,6 GiB tổng, khoảng 7 GiB khả dụng lúc chuẩn bị, với 2 GiB swap và mức swap dùng ban đầu bằng 0. Runner lấy min giữa `MemAvailable` và khoảng trống theo các giới hạn cgroup hữu hạn. Bộ đếm swap và major fault được so sánh khi kết thúc từng cấu hình.

Assembly GCC 15.2 dùng scratch OpenMP Scan khoảng 8 byte cho mỗi phần tử của đoạn luồng và vùng đệm giảm nhỏ theo p. Nhánh stack cấp tối đa khoảng 16 KiB cho scratch đoạn, còn đoạn lớn dùng heap. Runtime được cấu hình stack worker 8 MiB. Địa chỉ ảo của stack và allocator có thể vượt phần RAM resident, nên báo cáo dùng thêm peak RSS, major/minor faults để kiểm tra giả định.

## Dung lượng lưu trữ

- Mặc định 10 rep tạo 14.380 dòng timing, 150 mẫu wall TN06 và 1.260 dòng pha theo luồng. Các mẫu affinity TN09 lấy một lần trong warm-up đầu mỗi cấu hình, gồm p dòng thread và điểm mô tả các place của runtime.
- Các dòng CSV thời gian, chẩn đoán và pha về cỡ vài MiB. Bản ghi JSON theo cấu hình, bản chụp mã, logs, nhị phân, assembly và hình làm phần dung lượng còn lại. Dành khoảng 32–64 MiB cho một run mặc định, tăng theo lần thử lại, 30 rep và tùy chọn sanitizer.
- Smoke có 57 cấu hình, 114 rep, 16 hình và khoảng **2,32 MiB** tệp (tính cả hai build và logs). RSS cao nhất ghi trong diagnostics là **70,2 MiB** cho một tiến trình benchmark với n tối đa 4.099.

## Chi phí thực thi

Ma trận có 1.438 cấu hình, tổng **17.256** lần gọi có warm-up hoặc rep ở mặc định 10 rep. Mô hình tính theo lượt truy cập mảng chính của các kernel cho khoảng 27.685 GiB byte logic. Đây là tổng theo biểu thức trong mã, gồm byte có thể đọc/ghi qua cache. Thời gian theo mô hình chưa gồm công khởi tạo, xác thực, startup tiến trình, join/barrier và xuất đầu ra.

| Kịch bản mô hình theo thông lượng byte logic | Thành phần quét mảng ở 10 rep + 2 warm-up |
|---|---:|
| 5 GiB/s | 92 phút |
| 10 GiB/s | 46 phút |
| 20 GiB/s | 23 phút |

Các mức thông lượng trong bảng là giả định để thấy độ nhạy. Chi phí thực tế phụ thuộc đặc biệt vào Hillis–Steele ở mảng lớn, số barrier ở cấu hình B nhỏ, quản lý scratch của GCC và hiệu năng của các đội luồng trong WSL. Pilot n≤2^20 đo overhead và độ ổn định. Việc hiệu chỉnh mô hình cho phần vượt LLC cần dữ liệu ở mảng lớn khi chiến dịch được phép chạy.

Trong smoke, tổng thời gian 57 tiến trình benchmark là **0,376 s**, median **6,42 ms/cấu hình**, gồm startup, khởi tạo, hai warm-up, hai rep và xác thực. Nhân median này với 1.438 cho **khoảng 9,2 s** chi phí ở quy mô smoke, để tham chiếu phần cố định của chiến dịch. Hai suite tối ưu TN01 mất khoảng **2 phút 47 giây**. Toàn bộ smoke gồm build, hai suite sanitizer và tạo biểu đồ mất **5 phút 53 giây**. Số đo smoke lấy từ [diagnostics.csv](../runs/20261208T174810Z-smoke-a11ca98c/raw/diagnostics.csv), [tests](../runs/20261208T174810Z-smoke-a11ca98c/tests/) và [state.json](../runs/20261208T174810Z-smoke-a11ca98c/state.json).
