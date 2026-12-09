# Quyết định V3

**GO có điều kiện cho thu thập required (869), extension-no-tn06 (202), hoặc combined (1.071), theo cùng môi trường đã khóa và guard từng cấu hình.** Runner nghiệm thu; workload lớn 64/64 đơn vị kỹ thuật hợp lệ. Gap/CV cao được giữ và báo, không làm NO-GO kỹ thuật V3. Không xác nhận cả chiến dịch đã đo hay mọi cấu hình đủ RAM.

**TN06 15 nguồn và all 1.086: chưa nghiệm thu, gate chặn.** Calibration chỉ bao phủ n=2^20,p=4/16, không đủ suy rộng toàn lưới. Tiếp tục các TN khác bằng combined. Kết quả overhead cục bộ: p4=False, p16=False.

Bằng chứng: [20261209T015712Z-v3-smoke-9831358a](../runs/20261209T015712Z-v3-smoke-9831358a/manifest.json), [20261209T020122Z-v3-large-a0e09c94](../runs/20261209T020122Z-v3-large-a0e09c94/manifest.json), [20261209T020637Z-v3-profiling-11c5fc35](../runs/20261209T020637Z-v3-profiling-11c5fc35/manifest.json). Runner entry point mới kiểm tra schema/seal V3 và bằng chứng large cùng source/môi trường; không sử dụng gate V1/V2. Toàn bộ NO-GO cũ giữ nguyên. Các run phát triển không được đưa vào số đo chính thức. Không thay thuật toán/chương 1–4, không xóa run cũ, không commit/push; chưa chạy Full V3.
