# Kế hoạch thực thi nghiên cứu nhiễu TN06

Đã phê duyệt A/A và quy tắc dừng sớm. Thư mục này dùng thử nghiệm kỹ thuật riêng và chỉ đọc snapshot của pilot review01 và Combined.

Chạy từ WSL cùng ID. Tại ngày UTC thứ nhất chạy phiên 1 và 2. Ngày UTC kế tiếp hoặc sau đó chạy 3 và 4. Một ngày UTC khác chạy 5 và 6. Đợi ít nhất 30 phút sau khi phiên trước hoàn thành. Mỗi lệnh chỉ chạy một phiên và xuất checkpoint. Chỉ chạy dòng tiếp theo khi checkpoint là `CONTINUE`.

```bash
cd /mnt/c/Users/Cuongdz/parallel-computing/CuoiKi/experiments_v2/tn06_noise_study
python3 -B scripts/study.py technical
# Điền tên thư mục technical-* được in ra. Mỗi dòng aa chạy đúng một phiên.
TECH='technical-...'
python3 -B scripts/study.py seal noise01 --technical "$TECH"
python3 -B scripts/study.py aa noise01 1 --technical "$TECH" --execute
# Chờ 30 phút sau mỗi phiên. Giữ lịch hai phiên trên mỗi ngày UTC.
python3 -B scripts/study.py aa noise01 2 --technical "$TECH" --execute
python3 -B scripts/study.py aa noise01 3 --technical "$TECH" --execute
python3 -B scripts/study.py aa noise01 4 --technical "$TECH" --execute
python3 -B scripts/study.py aa noise01 5 --technical "$TECH" --execute
python3 -B scripts/study.py aa noise01 6 --technical "$TECH" --execute
python3 -B scripts/assess.py noise01
```

Lưu chiến dịch trong `evidence/aa-noise01`. Bước seal chạy lại fixture, kiểm tra hai binary kỹ thuật và ghi SHA-256 source, protocol, matrix, assessor và binary trước khi chạy. Manifest xác minh lần build dùng để đo khớp hash đã khóa. Mỗi phiên giữ telemetry guest/Windows, môi trường và stdout/stderr từng process. Runner tự xuất `SESSION_RESULTS.csv`, `SESSION_REPORT.md`, `AA_CHECKPOINT.json` và cập nhật báo cáo toàn run `AA_DECISION.json`. CSV toàn run gồm `paired-ratios.csv`, `windows.csv` và `window-summary.csv`. Lệnh assess có thể kiểm tra lại toàn bộ prefix phiên hoàn chỉnh mà không thực hiện phép đo.

Cận ngân sách là 15 phút thực thi cho mỗi phiên, 90 phút thực thi cho sáu phiên cộng thời gian nghỉ. Một process có timeout ≤60 giây hoặc ngân sách phiên còn lại. Ngân sách tính cả build và thu thập trong phiên, cộng phần kết thúc sampler và ghi trạng thái. Ngoại suy từ median M0 review01 cho thời gian trong timer của 49.536 lời gọi là khoảng 194 giây cho toàn ma trận, chưa gồm first-touch, warm-up, xác minh, tạo 1.344 process và ghi log. Batching có thể đổi per-call time nên đây chỉ là dự toán sơ bộ.

Runner dừng nếu sai tính đúng, mất team/affinity, thiếu RAM, có swap/major fault, sai dữ liệu nguồn, hết ngân sách hoặc đổi điều kiện cố định. Giữ log đã lưu, không chạy lại tự động bất kỳ phiên nào. Khi cả ba ứng viên đã vi phạm gate từng phiên trước phiên 6, runner ghi `EARLY_STOP_FUTILITY` và từ chối bắt đầu phiên tiếp theo. Khi vẫn còn ứng viên, runner đo đủ D0–D4 theo ma trận. Chỉ xét `COMPLETE_GO` sau sáu phiên đủ dữ liệu và toàn bộ gate. Sau A/A GO, trình riêng vòng paired M3/sham và điều kiện xác nhận phạm vi.

Dữ liệu ô nhớ lớn nhất của A/A là 128 MiB cho hai mảng, cộng dự phòng tối thiểu 768 MiB và overhead runtime. Không cần n=2²⁶ trong giai đoạn A/A. Nguồn native Linux nếu được xác nhận cần bản giao thức riêng, có thể tái dùng build và kỹ thuật kiểm tra, còn runner chính thức hiện khóa WSL2.
