# Đánh giá tối ưu và kích thước tile

V0–V5 là một chuỗi thay thiết kế. Các biến thể no_* hỏi một câu khác, tức bỏ một cơ chế trong bối cảnh V5. Tương tác giữa các kỹ thuật khiến hai tập so có thể cho hướng khác nhau. Bảng dưới dùng S=T comparator/T candidate và giữ đầy đủ chín tọa độ của mỗi cặp. Dòng bước V5/V4 và leave-one-out no_double_buffer trỏ cùng nguồn V4, không đếm như hai bằng chứng độc lập. [Tỷ lệ và nguồn](tables/matched_ratios.csv).

| So sánh | Cặp | Median S pooled | S>1 hai block | S<1 hai block | Nhanh chắc | Chậm chắc | Đổi dấu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| V1 vs V0 · thay cả hình học và đường điều phối | 9 | 0.589 | 0 | 9 | 0 | 8 | 0 |
| V2 vs V1 · padding | 9 | 1.015 | 5 | 2 | 2 | 0 | 2 |
| V3 vs V2 · pragma SIMD | 9 | 1.012 | 0 | 2 | 0 | 0 | 7 |
| V4 vs V3 · offset riêng | 9 | 0.997 | 2 | 1 | 0 | 0 | 6 |
| V5 vs V4 · đệm kép | 9 | 1.490 | 8 | 0 | 3 | 0 | 1 |
| V5 vs no_tiling | 9 | 0.908 | 2 | 5 | 0 | 1 | 2 |
| V5 vs no_padding | 9 | 1.119 | 4 | 0 | 1 | 0 | 5 |
| V5 vs no_simd_pragma | 9 | 1.084 | 5 | 0 | 0 | 0 | 4 |
| V5 vs no_private_offsets | 9 | 1.436 | 9 | 0 | 6 | 0 | 0 |
| V5 vs no_double_buffer (nguồn V4) | 9 | 1.490 | 8 | 0 | 3 | 0 | 1 |
| V5 vs Blocked-opt gốc | 9 | 0.971 | 3 | 2 | 1 | 0 | 4 |
| V5 vs Blocked | 9 | 0.952 | 1 | 4 | 1 | 0 | 4 |

- **Tiling.** Giới hạn B thay lượng input có khả năng ở cache và số vòng đồng bộ. V1 vs V0 còn đổi phạm vi scan thành nhiều tile và carry giữa tile, không phải tác động sạch của locality. V5 vs no_tiling kiểm tra bỏ tiling trong thiết kế V5. Kết quả hỗn hợp không ủng hộ “tiling luôn nhanh hơn”.
- **Padding.** Scratch bắt đầu căn 64 byte. Padding tách các ô của worker so với mảng liền kề. Biến thể này cũng đổi layout và đơn vị tải, nên số đo không tách phần chi phí false sharing. Biến động lớn của no_padding ở một tọa độ làm kết luận thiếu chắc chắn ở chính điểm đó.
- **SIMD.** Phép reduce tổng dùng SIMD; vòng ghi prefix địa phương vẫn có phụ thuộc giá trị trước. `vpaddq` YMM ở V5 và no_simd_pragma cho thấy compiler vector hóa cả hai biến thể ở worker đã build. Do đó thử nghiệm phân biệt chỉ thị pragma trong cấu hình hiện tại. [Kiểm tra assembly](tables/assembly_checks.csv).
- **Offset riêng.** Đọc p tổng trên mỗi worker thay single/shared_offsets và barrier công bố. Đánh đổi work O(p²) mỗi tile lấy ít đồng bộ global hơn. V5 so no_private_offsets và V4 so V3 dùng lân cận code khác, giải thích tại sao lợi ích không được quy cho riêng một phép đọc.
- **Đệm kép.** Nếu private offset vẫn dùng một buffer thì cần đợi mọi reader trước khi ghi lượt kế. Double buffer giảm barrier vòng lặp với chi phí bộ nhớ scratch nhỏ O(p). Hướng có lợi ở nhiều điểm nhưng không đủ dữ liệu để gán một hệ số chung cho mọi p/n.
- **V5 với Blocked-opt gốc.** Cả hai có cùng ý tưởng tổng khối, offset riêng và hai buffer, nhưng scratch, căn lề và codegen khác. Đối chứng là so hiện thực, không là một phép ablation độc lập. [Mẫu V5](../runs/20261209T021743Z-v3-combined-c26893a2/source/experiments_v2/src/tiled.inc) · [Kernel gốc](../runs/20261209T021743Z-v3-combined-c26893a2/source/src/scan.c).

![Ablation TN05 cho V5](figures/TN05_ablation.png)

## B so với mặc định

| n | p | B nhỏ nhất thời gian B1 | B nhỏ nhất thời gian B2 | B nhỏ nhất pooled | Số B chưa bị trội /12 |
| --- | --- | --- | --- | --- | --- |
| 2^20 | 2 | 2^19 | 2^19 | 2^19 | 6 |
| 2^20 | 4 | 2^18 | 2^15 | 2^18 | 9 |
| 2^20 | 8 | 2^18 | 2^17 | 2^17 | 8 |
| 2^20 | 12 | 2^18 | 2^18 | 2^18 | 7 |
| 2^20 | 16 | 2^17 | 2^18 | 2^18 | 7 |
| 2^23 | 2 | 2^18 | 2^16 | 2^18 | 5 |
| 2^23 | 4 | 2^15 | 2^16 | 2^16 | 10 |
| 2^23 | 8 | 2^18 | 2^16 | 2^16 | 7 |
| 2^23 | 12 | 2^20 | 2^20 | 2^20 | 7 |
| 2^23 | 16 | 2^17 | 2^20 | 2^20 | 11 |
| 2^26 | 2 | 2^17 | 2^18 | 2^18 | 7 |
| 2^26 | 4 | 2^19 | 2^20 | 2^16 | 6 |
| 2^26 | 8 | 2^19 | 2^19 | 2^19 | 6 |
| 2^26 | 12 | 2^18 | 2^15 | 2^19 | 7 |
| 2^26 | 16 | 2^18 | 2^19 | 2^19 | 8 |

Một B “chưa bị trội” chưa có một B khác nhanh chắc hơn theo IQR, hai median và chất lượng. Nó không phải khẳng định tương đương thống kê. Ưu tiên tập B và báo cả kích thước tile Bp, số tile, tail và độ loãng thread. n=2²⁶, p=4 minh họa ba B argmin khác nhau giữa hai block và pooled. Quy tắc tránh chọn cấu hình đẹp bằng một median. [Tập B và comparator](tables/block_choice.csv).

![B nhỏ, B mặc định và B lớn theo hai block](figures/TN07_block_size.png)

## TN05 · Tiến hóa phiên bản và tương tác giữa các kỹ thuật

![Thời gian V0–V5 ở chín tọa độ, hai measurement block và IQR](figures/TN05_evolution.png)

So sánh liên tiếp dùng phiên bản tiền nhiệm. Ablation dùng V5 làm target và bản bỏ một kỹ thuật làm baseline. So với implementation gốc giữ n, p và B tương thích, với V0 ánh xạ đúng về Blocked gốc. `no_double_buffer` cùng worker và nguồn với V4, nên hai hàng tương ứng là cùng bằng chứng. [Median và IQR từng phiên bản](tables/tn05_versions.csv) · [Baseline và tỷ lệ từng tọa độ](tables/matched_ratios.csv) · [Alias](tables/alias_map.csv).

| Target so baseline | N | Median pooled × | Nhanh cả hai | Nhanh chắc | Chậm chắc | Đổi hướng |
| --- | --- | --- | --- | --- | --- | --- |
| V1 / V0 | 9 | 0.589 | 0 | 0 | 8 | 0 |
| V2 / V1 | 9 | 1.015 | 5 | 2 | 0 | 2 |
| V3 / V2 | 9 | 1.012 | 0 | 0 | 0 | 7 |
| V4 / V3 | 9 | 0.997 | 2 | 0 | 0 | 6 |
| V5 / V4 | 9 | 1.490 | 8 | 3 | 0 | 1 |
| V5 vs bỏ private offsets | 9 | 1.436 | 9 | 6 | 0 | 0 |
| V5 vs bỏ double buffer | 9 | 1.490 | 8 | 3 | 0 | 1 |
| V5 vs Blocked gốc | 9 | 0.952 | 1 | 1 | 0 | 4 |
| V5 vs Blocked-opt gốc | 9 | 0.971 | 3 | 1 | 0 | 4 |

V4 dùng private offsets nên bỏ pha chia sẻ offset qua `single`, nhưng buffer đơn còn cần đồng bộ trước khi tile sau ghi đè partial sums. V5 đổi phiên hai buffer và bỏ điểm đồng bộ tái sử dụng, giữ barrier công bố partial sums mỗi tile. Khi bỏ private offsets khỏi V5, `single` gom offset cho team và thêm barrier ngầm. Private offsets đổi phần tính của một thread thành tổng số lần đọc/cộng O(p²) mỗi tile trên cả team để giảm phụ thuộc đồng bộ. V4/V3 gần 1× và thường đổi hướng. Hiệu quả offsets rõ hơn khi đối chứng trên nền có double buffer. V5/V4 đo thêm double buffer sau khi đã có private offsets. Các thay đổi tương tác qua số tile, thời gian chờ và truy cập scratch. Mỗi ablation có baseline riêng, nên cộng các tỷ lệ sẽ đếm chồng tác động. [Các cờ worker](../runs/20261209T021743Z-v3-combined-c26893a2/source/experiments_v2/src/kernels.c) · [Thân worker](../runs/20261209T021743Z-v3-combined-c26893a2/source/experiments_v2/src/tiled.inc).

`no_simd_pragma` bỏ chỉ thị OpenMP SIMD trong loop reduction. Vectorizer GCC vẫn hoạt động với các cờ tối ưu đã niêm phong. Trong build GCC 15.2, cả hai worker có `vpaddq` trên thanh ghi YMM ở reduction. Bằng chứng tĩnh xác nhận có vector code, chưa xác định tỷ lệ SIMD động hay chi phí mỗi pha. Scan có carry liên tiếp vẫn là vòng lặp phụ thuộc. Vì vậy phép đo đánh giá tác động bỏ pragma trong build này. So V5 với Blocked-opt gốc cho median theo lưới dưới 1×, một lợi thế chắc và bốn cặp đổi hướng. [Đối chứng assembly](tables/assembly_checks.csv) · [Cờ compiler và binary](tables/audit.json).
