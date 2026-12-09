# Nghiệm thu runner V3

PASS — [20261209T015712Z-v3-smoke-9831358a](../runs/20261209T015712Z-v3-smoke-9831358a/manifest.json). `scripts/test_v3.py`: bốn nhóm regression qua; `scripts/verify_v3_resume.py`: nghiệm thu hai block/resume qua. Hồ sơ máy đọc: [runner-verification.json](../runs/20261209T015712Z-v3-smoke-9831358a/runner-verification.json), [integrity-audit.json](../runs/20261209T015712Z-v3-smoke-9831358a/integrity-audit.json), [interrupt-audit.json](../runs/20261209T015712Z-v3-smoke-9831358a/interrupt-audit.json).

Kiểm thử SIGINT thực trong một đơn vị smoke nhỏ ở scratch: process benchmark con được dừng, attempt interrupted giữ nguyên; lần thử kế tiếp chạy đủ 10 rep mới, chỉ một attempt được chấp nhận, không ghép rep. Không sửa hoặc thêm rep vào run nghiệm thu.

Fresh build từ snapshot bằng GCC 15.2.0, flags đã khóa; không thay thuật toán. TN01: Ket qua: 945/945 test dat; Extended: 51940/51940 PASS. Binary/source/libgomp/environment được ghi và xác minh.

Khóa toàn bộ 1.438 logical / 1.086 nguồn / 352 alias theo khóa thực thi V3; năm phạm vi 869/202/15/1.071/1.086. Hai lịch độc lập, 11 nguồn smoke, 22 đơn vị measure/block, 220 rep và 44 warm-up. Dừng có chủ đích sau toàn bộ block 1; bảng thiếu block 2 không có pooled/Gap. Resume chỉ đo 11 đơn vị thiếu; toàn bộ file attempt block 1 giữ nguyên SHA-256. Resume lần hai không sinh attempt mới. Không ghép rep giữa attempt.

Tính trực tiếp median 20 rep cho mọi nguồn smoke khớp pooled export. Regression dùng phân phối mà median 20 rep khác trung bình hai median để bắt sai công thức; quartile inclusive/IQR, SD mẫu/CV, signed drift/Gap, cờ Gap25/CV20 đều được kiểm tra. Gap cao vẫn giữ 20 rep. Alias chỉ xuất logical_statistics/coverage, raw chỉ có nguồn độc lập. Kiểm tra sửa CSV, source, binary, provenance và raw bị từ chối trong scratch, không sửa run gốc. Gate schema 1/V1/V2 bị từ chối; SHA V1 vẫn f4d77efb39169343650009779fbed909cbf4ea07e63e2d5036f93523c65358c5.

SHA CSV V3: `b1c3b38c5198064726bf9d3fb51b43f4ccb36d827f0dab3b52162af3eb2873dc`. SHA protocol: `85f756b2ef3f3efdd94333b1e9e4a97338fc139298b75b9c050af6e0a9ead515`. Seal ở [v3-lock.json](../protocol/v3-lock.json).

Run smoke phát triển trước đó giữ nguyên để truy vết; không dùng trong nghiệm thu hay pooled V3. Không chạy preflight mục tiêu 32/32 V1/V2.
