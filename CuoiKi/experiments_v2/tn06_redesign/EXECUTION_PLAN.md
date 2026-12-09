# Kế hoạch thực thi TN06 cải tiến

1. Duyệt phương pháp, [ma trận](EXPERIMENT_MATRIX.csv), [giao thức](PROPOSED_PROTOCOL.md) và [tiêu chí](ACCEPTANCE_CRITERIA.md).
2. Sau khi duyệt, chạy một pilot mới từ WSL. Khóa các tệp giao thức, mã nguồn và ma trận bằng hash trong manifest của pilot. Hai phiên đo dùng cùng ID và cùng môi trường. Mỗi phiên gồm 40 process, 400 rep và 80 warm-up.
3. Chạy bộ đánh giá trên dữ liệu lưu. Xem quyết định từng tọa độ, cả bốn block và từng pha. Kết quả GO chỉ mở đề xuất xác nhận phạm vi tiếp theo. Quyết định nghiệm thu TN06 vẫn là bước riêng.

Ngân sách đề xuất là tối đa 30 phút thực thi qua hai phiên, cộng khoảng nghỉ tối thiểu 10 phút. Đây là giới hạn dừng, chưa có số đo elapsed của pilot. Điểm n=2²³ dùng khoảng 128 MiB cho hai mảng và dưới 1 MiB cho record. Runner yêu cầu thêm 768 MiB dự phòng. Dung lượng log ước tính vài chục MiB, phần lớn đến từ 491.520 delta của bốn lượt probe clock và 34.560 bản ghi tile của M2/M3/M4. Pilot không cần n=2²⁶ hoặc các cấu hình chính thức còn lại.

Các lệnh dưới đây dành cho sau khi duyệt. Thư mục đầu ra là `evidence/pilot-review01/`. Chạy phiên 2 sau khi phiên 1 kết thúc ít nhất 10 phút.

```bash
cd /mnt/c/Users/Cuongdz/parallel-computing/CuoiKi/experiments_v2/tn06_redesign
python3 -B scripts/study.py pilot review01 1 --execute
python3 -B scripts/study.py pilot review01 2 --execute
python3 -B scripts/assess.py review01
```

Nếu bất kỳ phiên nào dừng, giữ nguyên thư mục, xem log đơn vị cuối và ghi nguyên nhân. Pilot thiếu block chưa đủ để đánh giá. Với NO-GO do tiêu chí khoa học, xem nhóm kiểm tra trượt trước khi thiết kế phiên bản kế tiếp. M4 trượt gợi ý kiểm tra tác động của cấu trúc sampling. M2/M3 không khớp cho thấy hai vị trí đo có thể ảnh hưởng đại lượng. Nếu chỉ giới hạn độ phân giải trượt, xem xét báo nhóm pha lớn trong giao thức sau khi được duyệt.

Kiểm tra kỹ thuật độc lập dùng `python3 -B scripts/study.py technical`. Lệnh này chỉ chạy ca nhỏ và probe clock. `python3 -B scripts/study.py preserve` đối chiếu inventory SHA-256 của Combined. Cả hai lệnh kỹ thuật đã thực hiện trong lượt bàn giao.
