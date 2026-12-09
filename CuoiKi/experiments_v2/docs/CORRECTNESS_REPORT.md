# Báo cáo kiểm thử TN01

Đã thực thi trên i5-12500H trong Ubuntu/WSL2, GCC 15.2.0, GNU Make 4.4.1, Python 3.14.4. GCC báo `_OPENMP=201511` và biên dịch/chạy được inclusive scan dùng chỉ thị `inscan`. Suite mở rộng kiểm tra cỡ team tại vùng OpenMP của kernel và xác nhận tới 16 luồng.

## Kết quả thực tế

| Bộ kiểm thử | Build tối ưu | Build ASan + UBSan |
|---|---:|---:|
| Legacy `src/test_scan.c` | 945/945 PASS | 945/945 PASS |
| Extended `tests/correctness.c` | 51.940/51.940 PASS | 51.940/51.940 PASS |

Ví dụ Blelloch in kết quả `3 4 11 11 15 16 22 25` và được runner đối chiếu trong cả hai build. Suite gốc được biên dịch từ bản sao đúng mã nguồn, giữ nguyên dữ liệu, số luồng và số ca. Lượt chuẩn hóa runtime tắt dynamic, bắt đầu với p=1, dùng các p nội tại của suite sau đó và đặt policy chờ passive.

## Phạm vi mở rộng

- n = 0, 1, 2, 5, 11, 16, 17, 37, 97, 257, 1.031, 4.099. p = 1, 2, 3, 4, 6, 7, 8, 10, 12, 14, 16. Bộ dữ liệu gồm toàn 0, toàn âm, toàn dương, xen dấu và ba seed dữ liệu giả ngẫu nhiên. So sánh từng phần tử với Seq, hoặc với đầu vào trong ca Copy. Kiểm tra canary sau đầu ra.
- V0–V5, năm đối chứng và bản instrumentation dùng các block B=1, 3, 128, 32.768 ở các ca phù hợp. V5 và Blocked-opt gốc cùng được đối chiếu từng phần tử với Seq. Các ca nhỏ đi qua tile thiếu dữ liệu, n nhỏ hơn p, và nhiều lượt đổi buffer. Có 32 lượt gọi liền cho mỗi cài đặt Blocked-opt/V5 với output/workspace dùng lại, gồm hai lần n=524.305, p=16, B mặc định.
- Mỗi ca compaction chạy 0%, 10%, 25%, 50%, 75%, 100% với hai seed. Dùng nhãn duy nhất theo vị trí để phát hiện đảo thứ tự. So sánh số lượng với cả số lượng tính toán theo tỷ lệ và Seq, rồi so sánh từng phần tử và canary sau đoạn ghi.
- Bộ đếm gồm 6.468 ca scan gốc/Copy, 37.268 ca ablation, 3.388 ca profiling, 4.752 ca compaction và 64 lượt gọi lặp Blocked-opt/V5.

## Sanitizer và giới hạn

Build dùng `-O1 -g -std=gnu11 -fopenmp -fsanitize=address,undefined -fno-omit-frame-pointer -fno-sanitize-recover=all`, bật kiểm tra rò rỉ. Hai suite thoát mã 0, không có chẩn đoán ASan/UBSan trên lưới đã chạy. ASan/UBSan kiểm tra các truy cập vùng nhớ và hành vi bất định đã được instrument trong bản build. Các thư viện OpenMP hệ thống có mức instrumentation riêng. Race giữa các lần gọi đồng thời, lỗi chỉ xuất hiện ở kích thước rất lớn và các lỗi nội bộ runtime cần bằng chứng khác. Phân tích barrier và điều kiện gọi nằm trong [SOURCE_AUDIT.md](SOURCE_AUDIT.md).

## Smoke test của công cụ

Run `20261208T174810Z-smoke-a11ca98c` hoàn thành **57/57** cấu hình TN02–TN10 với **114 rep** có thời gian, 8 bản ghi phase theo rep/luồng, 12 bản ghi affinity, 16 hình và 0 cấu hình bị hoãn. `verify` xác nhận 114 khóa rep duy nhất. Smoke dùng n tới 4.099 nên số liệu phục vụ kiểm tra công cụ.

- n=4.099, p=4 trong TN09. Với false, mask gồm 16 vCPU. Với close, bốn mask đơn chứa CPU 0, 1, 2, 3. Với spread, chúng chứa CPU 0, 4, 8, 12. Đây là CPU guest.
- Dữ liệu `bin/kernels.s` của smoke có `vpaddq` trên thanh ghi YMM trong vòng reduce của cả V5 và no_simd_pragma. `vectorization.log` xác nhận dùng vector 32 byte tại vòng reduce. Việc bỏ pragma vẫn cho phép GCC tự vector hóa với cờ này.
- Nhật ký kiểm thử, manifest, raw CSV, summary và hình ở [thư mục smoke](../runs/20261208T174810Z-smoke-a11ca98c/). Kết quả probe nằm trong [pmu.json](../runs/20261208T174810Z-smoke-a11ca98c/pmu.json).

## Kiểm tra tiếp tục run và toàn vẹn dữ liệu

- Dừng có chủ đích Run ID `20261208T175446Z-smoke-4f15a234` bằng `KeyboardInterrupt` sau 5/57 cấu hình đã lưu. `verify` đọc được 10 rep. `resume` hoàn thành 52 cấu hình còn lại và giữ nguyên hash của các cấu hình đã lưu. Journal ghi đúng 57 lần khởi chạy cấu hình. `verify` cuối xác nhận 114 rep duy nhất và lần `resume` tiếp theo báo run đã hoàn tất. [Nhật ký run kiểm thử resume](../runs/20261208T175446Z-smoke-4f15a234/events.jsonl)
- Thử bản ghi rep lặp trong bộ nhớ và validator từ chối. Kiểm tra guard ở n=2^27 với RAM thấp, GCC khác bản đã phân tích và điều kiện RAM cao. Các phép kiểm tra guard dùng metadata và không gọi kernel ở kích thước đó. Đã đối chiếu thứ tự các quartile, speedup nội tại, weak efficiency và nhãn đo scratch của OpenMP Scan từ CSV smoke.
