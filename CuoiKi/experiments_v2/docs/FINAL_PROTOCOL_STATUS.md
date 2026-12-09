# Trạng thái giao thức cuối

Giao thức chẩn đoán phiên bản 2 nằm ở `protocol/stability_v2.json`. Quy tắc, thứ tự ưu tiên, lưới, seed, warm-up và ngưỡng được lưu trước khi đo. Run `20261209T004217Z-stability-v2-a0f6d96c` đã khóa PASSIVE/close làm ứng viên cho hai block xác nhận. Ứng viên chỉ đạt 12/32 nên chưa được đưa vào giao thức chiến dịch.

## Phạm vi và kiểm soát phiên bản

- Giao thức chiến dịch giữ 20 rep trong một block cấu hình, hai warm-up, và ma trận v1 gồm 869 phép đo required, 217 extension và 352 alias. Chia 2×10 có thể quan sát drift giữa hai block, nhưng làm thay đổi số warm-up, lịch, mô hình rep/resume và phạm vi thống kê. Thay đổi đó không sửa được gate độc lập đang thất bại và chưa áp dụng.
- Giữ CSV khóa v1 byte-for-byte. Không có thay đổi ngữ nghĩa thực thi của alias. Nếu promote policy mới sau một preflight đạt, phải version hóa CSV và hash, rà lại khóa alias theo wait/bind thực tế, cập nhật runner và giữ các mức false/close/spread riêng cho TN09 với wait cố định. Không dùng Pilot, Full cũ hay các phiên chẩn đoán làm rep chính thức mới.
- Lệnh locked chính thức yêu cầu `--execute --gate-run`. Gate đọc quyết định và dữ liệu hai block độc lập, đối chiếu phiên bản, hash và môi trường với giao thức đang hoạt động. Resume chính thức kiểm tra lại gate của Run ID. Ở giao thức v1, một kết quả với wait/bind khác baseline cần bản chiến dịch mới trước khi được chấp nhận. Extension/all còn cần nghiệm thu TN06 riêng. Smoketest có phạm vi giới hạn và dùng entry point riêng.

## Tệp triển khai và hash

| Tệp | Vai trò | SHA-256 |
|---|---|---|
| `protocol/stability_v2.json` | Quy tắc và lưới khảo sát/xác nhận | `687af14abee72fe9d05cc56f189e8e0b37e70e8a4bb0731a251328800aac4593` |
| `scripts/stability.py` | Khảo sát, chọn ứng viên, xác nhận độc lập | `240dffc4ab71e9a5d36e919d129a85e119dd5453d132a6175001a99c84aa2262` |
| `scripts/sample_windows.ps1` | Lấy mẫu host, chỉ đọc | `a8ae5ec711e33973895a362b1a0b3efe9a01c1a62e00217bffeb53ac858abc2a` |
| `scripts/validate_environment.py` | Thực thi lưới nhỏ theo số rep của manifest | `f5b1fa9f3c7e3667b1e1887cf6dbcc889a31dc19587fdd59396c95766b706b0c` |
| `scripts/go_gate.py` | Xác nhận gate trước launch/resume | `3f667fe270b4552ee27488e61afc9d71b3c16a93ef6cd252042fb3597c97654d` |
| `scripts/run.py` | Tích hợp gate vào locked required/extension/all | `b44c3edd365c1f530317713f472103715812ab9170a471e7123ae27cb2883aac` |
| `docs/FINAL_EXPERIMENT_MATRIX.csv` | Ma trận chiến dịch v1 hiện có | `f4d77efb39169343650009779fbed909cbf4ea07e63e2d5036f93523c65358c5` |

Tài liệu mới gồm HOST_ENVIRONMENT_CHECK, WAIT_POLICY_COMPARISON, STABILITY_CONFIRMATION, FINAL_PROTOCOL_STATUS và GO_NO_GO_DECISION. NEXT_STEPS, EXPERIMENT_PROTOCOL, EXPERIMENT_PLAN_FINAL, LOCKED_RUNNER_VERIFICATION và GO_NO_GO_FINAL có ghi chú vận hành hiện hành. Báo cáo chương 1–4, kernel gốc và các run cũ được bảo toàn.

## Dự toán

Chưa đủ dữ liệu để lập ETA dưới PASSIVE/close. Lưới xác nhận chỉ có tối đa n=2^20, độ lặp lại chưa đạt và workload lớn chưa chạy. Các ước tính khoảng 23 phút required và 34 phút all trong [RESOURCE_ESTIMATE_FINAL.md](RESOURCE_ESTIMATE_FINAL.md) thuộc mô hình Full cũ và policy cũ. Giữ riêng hai nguồn.

## Kiểm tra runner

Smoke `20261209T004402Z-locked-smoke-8bcd37df` chạy cả hai suite TN01 (945/945 và 51.940/51.940), bị ngắt có chủ đích ở 2/11 cấu hình rồi resume đúng 9 cấu hình. Hash hai cấu hình đã lưu giữ nguyên, journal có 11 lần bắt đầu và báo hoàn tất khi resume lại. Bản runner hiện tại xác minh **220 rep duy nhất**, cùng coverage và alias. Kiểm tra riêng entry point chính thức cho required, extension và all đều trả **NO-GO 12/32** với Run ID xác nhận vừa đo. Lệnh bỏ `--gate-run` cũng bị từ chối. Các kiểm tra từ chối không tạo run mới. [Journal smoke](../runs/20261209T004402Z-locked-smoke-8bcd37df/events.jsonl) · [Coverage smoke](../runs/20261209T004402Z-locked-smoke-8bcd37df/summary/coverage.csv)
