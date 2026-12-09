# Dự toán cuối

## Thời gian Pilot và Full cũ

Dự toán **chỉ dựa trên Pilot** bao phủ 128/1.086 phép đo khóa: 13,73 s mô hình thời gian tiến trình, cộng 162,45 s TN01 cho phần biết được. 958 cấu hình ngoài phạm vi đối chiếu Pilot. [Dự toán Pilot](FULL_RUN_ESTIMATE.md)

**Nguồn bổ sung độc lập là Full cũ**: 25 phút 59 giây wall, 1.347,61 s cộng dồn tiến trình benchmark, 166,09 s TN01, khoảng 45,30 s build, điều phối và xuất dữ liệu. Mỗi ID đo trực tiếp của ma trận khóa có đối chứng trong Full cũ. Dự trù theo từng ID là elapsed tiến trình cũ cộng 10 × mean của 10 rep cũ. Công thức giữ nguyên 2 warm-up và các khâu ngoài vùng đo. Bảng tổng cộng mẫu dưới điều kiện cũ, có biến động do p cao.

| Phạm vi | Elapsed tiến trình cũ của các ID tương ứng | Phần 10 rep tăng thêm | Ước lượng tiến trình ở 20 rep | Wall tham khảo, cộng 211,39 s/setup cho mỗi run |
|---|---:|---:|---:|---:|
| Required | 699,71 s | 463,75 s | 1.163,46 s | ~22 phút 55 giây |
| Extension | 384,86 s | 277,32 s | 662,18 s | ~14 phút 34 giây |
| All | 1.084,56 s | 741,07 s | 1.825,64 s | ~33 phút 57 giây |

Hai run riêng lặp TN01 và build, đồng thời extension riêng thiếu 15 nguồn alias TN07 nằm ở tier required. Một Run ID all có đủ nguồn alias. Đây là mô hình đặt cửa sổ thực thi, không bao gồm retry hoặc thay đổi policy môi trường. Warm-up nằm trong elapsed tiến trình cũ. Hai block preflight lần này tốn tổng 4,50 s tiến trình cho phần đo, trước TN01 và ngoài Full. TN01 của validation mới tốn 242,61 s, dài hơn 76,52 s so với chi phí TN01 dùng trong mô hình Full cũ. [Chẩn đoán Full cũ](LEGACY_FULL_ANALYSIS.md)

## Khối lượng và tài nguyên

- Required **869 cấu hình, 17.380 rep, 1.738 warm-up**. Extension **217 cấu hình, 4.340 rep, 434 warm-up**. All **1.086 cấu hình, 21.720 rep, 2.172 warm-up**. TN01 chạy hai suite mỗi Run ID. Tất cả 20 rep chính thức chạy liên tiếp sau hai warm-up của một cấu hình, đúng giao thức đã khóa.
- Full cũ ghi max RSS ~3,00 GiB với n≤2^27. Ước tính footprint tối đa required 2 GiB, extension 3 GiB. Ngưỡng RAM khả dụng tối đa sau dự phòng lần lượt 2,75 và 3,75 GiB. Guard đo ở thời điểm cấp phát.
- Full cũ chiếm 11.527.921 byte (~10,99 MiB). Dành 32–64 MiB/run cho số rep tăng, snapshot ma trận, tổng hợp alias, biểu đồ và log retry.
- Hillis–Steele n=2^27 đứng đầu chi phí Full cũ theo elapsed tiến trình, khoảng 25,08–43,19 s/cấu hình ở 10 rep, với p=1 lâu nhất. n=2^26 p=1 gần 20 s. Cần giữ ưu tiên quan sát các cấu hình này và Blelloch lớn, Par3 lớn, Blocked-opt B nhỏ. [Ma trận và giới hạn từng dòng](FINAL_EXPERIMENT_MATRIX.csv)
