# Kiểm toán dữ liệu Combined và các hồ sơ TN06

Run `20261209T021743Z-v3-combined-c26893a2` vượt xác minh chỉ đọc của runner gốc. Hàm verify kiểm tra manifest/schema, protocol/matrix, các hash nguồn/binary, lịch, từng stdout và bản ghi accepted, và so các export với bảng tái tạo. Phân tích độc lập tái tính descriptive statistics và đối chiếu export, đồng thời kiểm tra lại khóa thực thi và baseline phù hợp theo từng TN. [Receipt chi tiết](tables/audit.json) · [Manifest gốc](../runs/20261209T021743Z-v3-combined-c26893a2/manifest.json).

## Kết quả về tính đầy đủ và provenance

Đủ 1.071 nguồn, 2.142 measure/block, 21.420 rep, 4.284 warm-up, 1.423 yêu cầu logic. Có đúng 2.142 attempt đã bắt đầu và được chấp nhận. Mọi rep đúng index 0…9 theo khóa nguồn/block, cùng attempt, dương hữu hạn. So stdout với digest và parse lại trước khi chấp nhận. Tất cả process exit 0, đúng team, không major fault timed, không đổi swap counters và không vượt timeout. Kiểm tra RAM trước cấp phát, RAM khả dụng nhỏ nhất 6.393 GiB, peak RSS lớn nhất 3.002 GiB, tổng elapsed các process 2637.83 giây. Fresh build được kiểm toán qua log có sẵn, không build hoặc benchmark lại trong bước này. [Từng process](tables/process_audit.csv) · [Raw](../runs/20261209T021743Z-v3-combined-c26893a2/summary/raw.csv).

TN01 xác nhận Ket qua: 945/945 test dat và Extended: 51940/51940 PASS. Driver kiểm tra từng phần tử ở hai mốc chính đã khóa, compaction kiểm count mỗi rep. Đây là xác minh guard của phép đo và kết quả đã ghi, không phải chạy lại tính đúng. Với dữ liệu này, 1000n vẫn nằm trong miền int64, giúp phép cộng chính xác khi thay thứ tự. [Driver](../runs/20261209T021743Z-v3-combined-c26893a2/source/experiments_v2/src/bench.c) · [Log suite](../runs/20261209T021743Z-v3-combined-c26893a2/tests).

| TN | Logic | Nguồn thuộc TN | Alias | Nguồn phân biệt trong TN | Trạng thái |
| --- | --- | --- | --- | --- | --- |
| TN01 | 2 suite | — | — | — | Đạt correctness |
| TN02 | 444 | 444 | 0 | 444 | Đủ phạm vi Combined |
| TN03 | 230 | 75 | 155 | 230 | Đủ phạm vi Combined |
| TN04 | 60 | 0 | 60 | 60 | Đủ phạm vi Combined |
| TN05 | 108 | 81 | 27 | 99 | Đủ phạm vi Combined |
| TN07 | 180 | 165 | 15 | 180 | Đủ phạm vi Combined |
| TN08 | 95 | 0 | 95 | 95 | Đủ phạm vi Combined |
| TN09 | 72 | 72 | 0 | 72 | Đủ phạm vi Combined |
| TN10 | 234 | 234 | 0 | 234 | Đủ phạm vi Combined |
| TN06 | 15 ngoài Combined | 15 chưa đo | 0 | 0 đã đo chính thức | Chưa nghiệm thu |

Ma trận V3 đầy đủ 1.438 logic, 1.086 nguồn và 352 alias. Loại riêng 15 nguồn TN06 theo phạm vi không làm giảm số alias. Khóa gồm kernel hiệu dụng, n/p, B có ý nghĩa, retention, seed, wait/bind/places, timing scope và affinity probe. Các alias giữ đúng `measure_id` và block trong cùng run. TN05 có 108 yêu cầu nhưng 99 nguồn phân biệt trong TN vì có reuse nội bộ. TN04/TN08 toàn reuse, không cộng 60/95 như nguồn độc lập bổ sung. [Ma trận khóa](../runs/20261209T021743Z-v3-combined-c26893a2/protocol/FINAL_EXPERIMENT_MATRIX_V3.csv) · [Ánh xạ đầy đủ](tables/alias_map.csv).

## Baseline và sai khác ở lớp export

| TN | Baseline hoặc tiêu điểm so sánh |
|---|---|
| TN01 | Tham chiếu tuần tự cho output và count, không timing baseline |
| TN02/TN03 | Seq cùng n và self p=1 cùng kernel. So omp_scan giữ nhãn scratch trong timer |
| TN04 | Cùng kernel n=w, p=1, w=n/p. Ghép các nguồn sẵn có qua TN04 |
| TN05 | Cặp Vj/Vj−1, V5 so leave-one-out hoặc gốc tại cùng n,p |
| TN06 | Chỉ các baseline trong từng run hiệu chỉnh/đối chứng riêng |
| TN07 | Blocked-opt B=32768, cùng n,p, block |
| TN08 | Copy cùng n,p và block; mô hình lưu lượng báo riêng |
| TN09 | false cùng thuật toán, n,p, block và chế độ probe, so phụ close |
| TN10 | Seq cùng n/retention, self p=1, Fused/Par3 cùng p để xét thuật toán |

Bộ bảng mới có 2.229 so sánh ghép baseline (kể cả cặp đồng nhất để kiểm tra đường tham chiếu). Không thiếu baseline trong tập so sánh định nghĩa ở đây. Baseline trong trường hợp thao tác hay thuật toán khác nhau được diễn giải theo đúng timing scope thực tế. Đây là các phép đối chiếu có thể chia sẻ nguồn, không phải số lần chạy độc lập. [Baseline coverage](tables/baseline_coverage.csv) · [Cặp đã ghép](tables/matched_ratios.csv).

**Giới hạn export gốc.** 495 ô self trong logical statistics TN07 thuộc 165 yêu cầu B khác mặc định × ba cách tóm tắt tham chiếu p=1 mà không khóa cùng B. Chúng không dùng trong phân tích. So B mặc định cùng p hợp lệ và tính lại từ raw. Cột `baseline_missing_reason` export vốn mô tả thiếu Seq chung, không phải định nghĩa tất cả baseline TN. Giữ nguyên file gốc. [Danh sách ngoại lệ export](tables/legacy_baseline_exceptions.csv).

**TN06 CSV checkpoint.** Cột `p90_abs` ở session CSV của noise01 lưu cờ vì trùng tên với đại lượng. JSON giữ giá trị số, và tái tính nearest rank từ paired ratios khớp từng ô. Bảng mới dùng hai cột `p90_abs` và `pass_p90_abs`. Không đổi quyết định hoặc dữ liệu gốc. [P90 tái tính](tables/tn06_noise01.csv).

## Tái lập và kiểm tra bất biến

GCC 15.2.0, flags `-O3 -march=native -std=gnu11 -fopenmp`. Công cụ đọc và xuất có thể chạy lại mà không cần executable benchmark. Bộ verify đã đối chiếu 41 file hồ sơ TN06 followup, 360 file review01 và 916 file noise01 theo checksum, đồng thời verify 8/8 block mỗi lượt profiling và 64/64 của xác nhận workload lớn. Dữ liệu xác nhận khác Run ID không dùng thay baseline Combined. SHA-256 toàn bộ 8.635 file Combined được đối chiếu với inventory cũ, và bản báo cáo cuối kỳ được đối chiếu trước/sau phân tích. [Receipt bảo toàn](tables/preservation.json).

## Kiểm toán độc lập khi review

Từ raw, script thứ hai tái tính median, CV và phân vị mỗi block, cùng median trực tiếp của 20 rep. Sau đó nối ma trận niêm phong theo cả ID logic và ID nguồn của target và baseline. Kiểm tra khớp các chiều theo từng phép so sánh, cả hai hướng nhanh/chậm chắc, ratio envelope, efficiency và tổng throughput weak scaling. Ngoại lệ scope omp scan so Seq được ghi rõ. [Kiểm tra thực thi](scripts/review_metrics.py) · [Số hàng theo TN và phép so sánh](tables/final_baseline_audit.csv).

| Phạm vi | Số lượng đã kiểm tra |
| --- | --- |
| Nguồn độc lập | 1.071 |
| Measurement block | 2.142 |
| Repetition | 21.420 |
| Cấu hình logic | 1.423 |
| Alias | 352 |
| Nguồn Gap >25% | 200 |
| Hàng tỷ lệ kiểm tra lại từ raw | 2.229 |
| Baseline thiếu | 0 |
