# Phân tích chuyên sâu Pilot

Nguồn là [Pilot 20261208T180927Z-pilot-15ad48ea](../runs/20261208T180927Z-pilot-15ad48ea/manifest.json). Mỗi điểm chỉ có ba rep. TN05/TN06 so các cấu hình chạy ở các thời điểm độc lập.

## TN05 · V5 và đối chứng

| n=2^20 | V5 median [min, max], µs | Blocked-opt gốc median [min, max], µs | Tỷ lệ thời gian V5/gốc |
|---|---:|---:|---:|
| p=4 | 265,78 [232,30; 313,14] | 323,14 [276,87; 337,68] | 0,82 |
| p=16 | 15.996,63 [15.950,12; 16.000,68] | 4.467,79 [2.858,27; 8.989,11] | 3,58 |

V5 cùng cách tính offset/carry và lịch đệm kép với Blocked-opt, nhưng cấp scratch theo lời gọi và căn lề tường minh. Kernel gốc dùng scratch tĩnh và bản biên dịch có cách bố trí khác. Kết quả xác nhận V5 dùng được như bản tương đương thuật toán để đối chứng, chênh lệch thời gian hiện chưa quy được về một thay đổi cụ thể. [Mã biến thể](../src/kernels.c) · [Mã gốc đã build trong Pilot](../runs/20261208T180927Z-pilot-15ad48ea/source/src/scan.c)

| Cặp đối chứng | Điều được cô lập và điều còn đi kèm |
|---|---|
| V0 → V1 | Chuyển từ một khối trên mỗi luồng sang nhiều tile. V1 tính carry, tính offset theo tile và thay số barrier cùng với tiling. Đây là tác động gộp của tổ chức tile. |
| V1 → V2 và V5 ↔ no_padding | Thay stride scratch và bố trí cache line, giữ các pha của từng cặp. Assembly no_padding còn vector hóa phần cộng tổng khối. Chênh lệch nếu lặp lại gồm tác động layout lên codegen và truy cập, chưa cô lập được false sharing bằng bộ đếm. |
| V2 → V3 và V5 ↔ no_simd_pragma | Thay việc chỉ thị compiler, giữ biểu thức reduce. Cả hai hướng so đều có mã vector ở cả hai phía. Đối chứng hiện tại đo tác động của pragma trong cùng cách build. |
| V3 → V4 và V5 ↔ no_private_offsets | Đổi cách tính offset, số phép cộng và giao thức đồng bộ. `single` có barrier công bố offset bắt buộc. Gọi tên đây là so sánh chiến lược offset. |
| V4 → V5 | Đệm kép đi kèm bỏ barrier bảo vệ tái sử dụng buffer. Giữ hai thay đổi như một kỹ thuật đồng bộ hợp lệ. |
| V5 ↔ no_tiling | Đổi B hiệu dụng thành ceil(n/p), số tile và số barrier đồng thời. Phân tích theo chiến lược chia dữ liệu. |
| V4 ↔ no_double_buffer | Hai nhãn gọi cùng `tiled_v4`. Ở p=16 median 23,95 và 8,21 ms, trong khi ở p=4 là 235,26 và 234,59 µs. Sự khác biệt ở p=16 là bằng chứng về tính lặp lại của môi trường, chưa quy được cơ chế cụ thể. Ma trận khóa dùng chung một phép đo cho hai nhãn. |

Trong assembly Pilot GCC 15.2.0, vòng reduce của `tiled_v2._omp_fn.0`, `tiled_v3._omp_fn.0`, `no_simd_pragma._omp_fn.0` và `tiled_v5._omp_fn.0` có `vpaddq` trên `%ymm0` với toán hạng từ bộ nhớ. Vector rộng 32 byte xử lý bốn giá trị int64 mỗi lần. Kết quả này chỉ hỗ trợ so sánh bật/tắt pragma. Thử nghiệm kinh phí riêng để ước lượng lợi ích của vector hóa cần một đối chứng scalar kiểm soát ở đúng vòng reduce và xác minh lại assembly, vì tắt vector toàn file có thể thay thêm các pha khác. [Assembly Pilot](../runs/20261208T180927Z-pilot-15ad48ea/bin/kernels.s) · [Compiler report](../runs/20261208T180927Z-pilot-15ad48ea/bin/vectorization.log) · [Mẫu triển khai tile](../src/tiled.inc)

## TN06 · Overhead quan sát được

Tại n=2^20, B=32.768, wall median profiling/V5 tương ứng **0,68×** ở p=4 (179,50/265,78 µs) và **0,60×** ở p=16 (9,56/16,00 ms). Hai phép so lấy từ các tiến trình khác nhau. Tỷ lệ dưới 1 ở cả hai cặp chưa cho phép ước lượng chi phí instrumentation. Trước khi giải thích số pha, đo V5 và profiling cùng n/p/B/policy trong hai block luân phiên thứ tự A–B rồi B–A. Báo chênh lệch wall theo cặp và khoảng phân tán. Kết quả pha dùng đơn vị thread-seconds hoặc wall-seconds theo cột tương ứng. [Phase totals Pilot](../runs/20261208T180927Z-pilot-15ad48ea/summary/phase_totals.csv)

## Độ biến động và p=12/14/16

CV dùng độ lệch chuẩn mẫu chia trung bình theo từng cấu hình. Median CV là **6,26%**, P90 **35,42%**, **78/206** cấu hình trên 10% và **43/206** trên 20%. Các nhóm p=1/4/16 có median CV lần lượt **4,82% / 9,72% / 10,66%**, và **1/70, 16/68, 26/68** cấu hình trên 20%. TN05 có 11/24, TN07 có 3/6 cấu hình trên 20%. Tại TN03 Blocked n=2^20, p=16, min/max là 169,7/15.964,5 µs, CV 160,21%. Có cả trường hợp các rep đều chậm gần như nhau, ví dụ V5 p=16. Vì vậy kiểm tra CV cần đi cùng khả năng lặp lại giữa các block. Giữ mọi rep hợp lệ, kèm median, IQR, SD, CV và chỉ số theo block.

Pilot chỉ đo hiệu năng p=1,4,16. Chuyển tiếp **12→14, 14→16 và 12→16 chưa đo được** bằng Pilot. TN01 xác nhận tính đúng ở các team này nhưng không cung cấp timing. Kịch bản giữ cả ba mức trong TN03 và yêu cầu preflight đủ 12/14/16. Các mẫu tăng thời gian gần 8–16 ms gợi ý kiểm tra lập lịch, chờ barrier và tài nguyên host. Chưa có dữ liệu để quy kết cơ chế. [Thống kê theo cấu hình](../runs/20261208T180927Z-pilot-15ad48ea/summary/statistics.csv)

## Bộ nhớ, binding và telemetry

- Footprint in/out tại n=2^20 là 16 MiB. Các kernel có scratch có thể vượt 18 MiB L3, nhưng Pilot chưa có dải working set lớn để tách cache khỏi DRAM. 0 major fault và swap snapshot giữ nguyên loại bỏ dấu hiệu paging ở phạm vi đo đã lưu. Minor fault vẫn có thể xảy ra, đặc biệt với scratch runtime.
- TN09 đã xác nhận false cho mask chứa vCPU 0–15, close với p=4 quan sát vCPU 0–3, spread với p=4 quan sát 0/4/8/12. Chính sách ảnh hưởng được ghi theo vCPU guest. Chưa xác minh ánh xạ P-core/E-core hoặc chuyển động luồng trong cả khoảng đo.
- **Nhiệt độ và xung CPU chưa đo được** trong Pilot. Speedup, binding và mẫu ở p cao không đủ chứng minh throttling, khác biệt P-core/E-core hoặc giới hạn DRAM. Probe task-clock mở được, cycles/instructions/cache-misses trả ENOENT và sysfs guest thiếu nguồn IMC. [Affinity](../runs/20261208T180927Z-pilot-15ad48ea/raw/affinity.csv) · [Probe PMU](../runs/20261208T180927Z-pilot-15ad48ea/pmu.json)
