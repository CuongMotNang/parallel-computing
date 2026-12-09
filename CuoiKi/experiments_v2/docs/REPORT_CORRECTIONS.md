# Điểm cần cập nhật trong báo cáo chương 1–4

Các đề xuất dưới đây dùng khi biên tập báo cáo sau chiến dịch i5-12500H. Số liệu lịch sử được ghi theo i5-1335U.

## Chương 1 · Phạm vi và đóng góp

- Nêu điều kiện các tổng trung gian nằm trong miền `int64_t`. Đưa biên đầu vào của giao thức vào mục phương pháp.
- Mô tả tiling là cách tăng khả năng giữ dữ liệu trong cache giữa hai lượt đọc. Mã Blocked-opt có 24n byte lượt truy cập logic vào in/out. Công thức 16n/T dùng một lượt đọc và một lượt ghi để chuẩn hóa. Lưu lượng DRAM còn tùy cache, write allocation, writeback và hệ thống.
- Gắn phát biểu về tốc độ, cân bằng tải và nút thắt với máy và giao thức đã đo. Kết luận theo roofline cần bằng chứng hỗ trợ giả thuyết bão hòa băng thông.

## Chương 2 · Mô hình và phần cứng

- Seq trong mã có **n** lần thực thi `s += in[i]` với s bắt đầu từ 0. **n−1** là số phép cộng của dạng khởi tạo từ phần tử đầu với n≥1.
- Dùng hai hệ số tăng tốc. `T_seq/T_a(p)` đánh giá tương quan với baseline tuần tự, `T_a(1)/T_a(p)` theo dõi khả năng mở rộng của chính thuật toán. Dùng p thực tế để tính efficiency.
- Ghi rõ thứ tự hợp hàm affine trong bảng ứng dụng. Với f(x)=ax+b và g(x)=cx+d, f∘g có hệ số (ac, ad+b), còn g∘f có (ac, bc+d). Giữ thứ tự này trong ví dụ truy hồi.
- Hiệu chỉnh arithmetic intensity theo từng kernel và theo mẫu số byte truy cập thuật toán hoặc byte DRAM. Copy là phép đo tham chiếu cùng máy, kích thước, số luồng và policy. Effective bandwidth của Scan có thể vượt Copy trong một số cấu hình do cache, trình biên dịch hoặc cách truy cập bộ nhớ.
- Trình bày thông số 4 P-core, 8 E-core và 16 luồng của Intel cùng topology WSL2 quan sát được là 8 core báo cáo, 2 luồng/core và 16 vCPU. Affinity trong TN09 xác nhận mask/vCPU guest. Quy kết cho P-core/E-core cần ánh xạ host đã được xác minh. [Intel i5-12500H](https://www.intel.com/content/www/us/en/products/sku/96141/intel-core-i512500h-processor-18m-cache-up-to-4-50-ghz/specifications.html)

## Chương 3 · Bảng work, thời gian và barrier

Với n>0, đặt `L = ceil(log₂ n)`, `m = 2^L`, `K = ceil(n/(pB))`. Đếm biểu thức trong C trước tối ưu của compiler, và đếm join riêng với barrier trong vùng parallel.

| Phiên bản | Hiệu chỉnh |
|---|---|
| Hillis–Steele | `nL − (2^L − 1)` phép cộng. Có 1 barrier sao chép đầu, 2 barrier mỗi mức (cuối for và cuối single), thêm 1 nếu L lẻ để sao chép về out, rồi join. Span lý thuyết theo các mức và số barrier của mã là hai đại lượng riêng. |
| Blelloch inclusive | `2(m−1) + n` phép cộng, thêm `m−1` cặp cập nhật trong down-sweep. `2m−2` đếm phép cộng của hai lượt cây. Với n=m, bản inclusive dùng `3n−2`. Có `2L+3` barrier trong vùng cùng join. |
| Blocked với pha 2 tuần tự | Mã hiện tại dùng single quét p tổng khối. Work phép cộng là `2n+p`, thời gian tính theo phân hoạch là `Θ(ceil(n/p)+p)`, cùng 2 barrier trong vùng và join. |
| Blocked với pha 2 song song | Dùng scan cây work-efficient của p tổng khối cho work `Θ(n+p)` và thời gian lý tưởng `Θ(ceil(n/p)+log p)`. Đây là biến thể lý thuyết. Khi triển khai cần tính thêm barrier mỗi tầng. |
| Blocked-opt | Mỗi tile mỗi luồng cộng p giá trị để tính tot, t giá trị vào offset và một lần cộng vào carry. Số phép cộng là `2n+K[p²+p(p−1)/2+p]`. Work `Θ(n+Kp²)`, thời gian lý tưởng trên p luồng `Θ(ceil(n/p)+Kp)`, cộng chi phí K barrier và join. Với n chia hết cho pB, hạng offset là `Θ(n/B)` theo luồng, hạng work thêm là `Θ(np/B)`. Ghi cả trường hợp tile cuối ngắn. |
| OpenMP Scan | Chỉ thị chuẩn mô tả ngữ nghĩa inclusive. Scratch và đồng bộ tùy GCC/libgomp. Với GCC 15.2 tại đây, assembly cho thấy có nhánh malloc/free trong kernel. [Đặc tả OpenMP 5.2](https://www.openmp.org/spec-html/5.2/openmpse28.html) |

Đổi tên cột “Lưu lượng DRAM” trong bảng thành “Ước lượng truy cập các mảng chính”. Với Hillis–Steele, mức off có `8(3n−off)` byte và còn các lượt sao chép. Đây là số byte logic, gồm cả toán hạng có thể còn trong cache hoặc thanh ghi. Tách cột cho số đo DRAM nếu có bộ đếm IMC đã xác minh.

## Chương 4 · Cài đặt và giao thức

- Ghi điều kiện p hiệu dụng của bộ đệm `MAX_THREADS=256`, scratch tĩnh dùng chung và ràng buộc gọi tuần tự cần cho mã gốc. Căn đầu mảng 64 byte giúp kiểm soát alignment, còn ranh giới đoạn của từng luồng phụ thuộc n, p và B.
- `omp simd reduction` hướng dẫn compiler. ISA và khả năng tự vector hóa phụ thuộc cờ và bản GCC. Assembly của TN05 hiện cho thấy cả V5 và bản bỏ pragma dùng `vpaddq` trên YMM ở pha reduce. Pha scan phụ thuộc tiền tố được phân tích riêng.
- Giữ “945/945” cho suite lịch sử. Ví dụ Blelloch nằm ngoài bộ đếm. Ghi phạm vi và kết quả suite mới lấy từ TN01.
- Sửa số lần lặp của dữ liệu i5-1335U theo bảng. Cấu hình block size lịch sử có 20 lần, trong khi mặc định của script là 10.

| CSV cũ | Số cấu hình theo số lần lặp |
|---|---|
| `size.csv` | 132 cấu hình × 10, 22 Hillis–Steele × 3 |
| `strong.csv` | 36 × 10, 7 Hillis–Steele × 3 |
| `strong_small.csv` | 43 × 30 |
| `weak.csv` | 20 × 10 |
| `block.csv` | 13 × 20 |
| `bind.csv` | 42 × 10 |
| `compact.csv` | 15 × 10 |

Mô tả v2 theo manifest. Mỗi cấu hình dùng 2 warm-up, mặc định 10 rep chính thức, seed, thời gian vùng kernel, kiểm tra ngoài vùng đo, số luồng quan sát, thống kê và điều kiện hoãn do paging. Các bảng và biểu đồ v2 đọc dữ liệu của từng Run ID.

