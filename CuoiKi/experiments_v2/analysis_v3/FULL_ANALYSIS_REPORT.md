# Báo cáo phân tích Combined V3 và TN06

Nghiên cứu thực nghiệm WSL2 kết thúc tại `20261209T021743Z-v3-combined-c26893a2` và ba bước kiểm chứng TN06 đã lưu. Câu hỏi trung tâm là hiệu quả của các cách tính prefix/compaction theo kích thước, đội luồng và tối ưu, cùng độ bền của kết luận khi đổi block. Bằng chứng mạnh nhất là lợi ích Fused so Par3 trong phạm vi lưới. Việc thêm luồng, tối ưu riêng hay đổi affinity phụ thuộc n, p, baseline và biến động. [Tổng kết bằng chứng](RESEARCH_FINDINGS.md).

## Thiết kế và dữ liệu

Combined chứa 1.071 nguồn, 1.423 yêu cầu logic, 352 alias, 2.142 process/block và 21.420 rep. WSL2 i5-12500H, 16 vCPU, GCC 15.2, kernel và cgroup ghi trong manifest. OpenMP PASSIVE, spread và places threads làm nền. Seed dữ liệu cố định, hai lịch có seed xáo trộn riêng, hai warm-up mỗi process. So sánh chung theo tọa độ trong cùng block giảm rủi ro so chéo thời điểm nhưng không bảo đảm hai process có cùng cache, nhiệt độ hay lịch CPU. [Giao thức niêm phong](../runs/20261209T021743Z-v3-combined-c26893a2/protocol/EXPERIMENT_PROTOCOL_V3.md) · [Kiểm toán](DATA_INTEGRITY_AUDIT.md).

## Công thức và cách kết luận

| Đại lượng | Công thức và phạm vi |
|---|---|
| Timing mô tả | Median, mean, min/max, SD mẫu, CV=SD/mean, Q1/Q3 inclusive và IQR=Q3−Q1 |
| Pooled | Median trực tiếp của 20 rep. Không lấy trung bình hai median |
| Gap và drift | max(M1,M2)/min(M1,M2)−1 và M2/M1−1 |
| Speedup trong block | T_baseline/T_kernel từ cùng block. Pooled ratio dùng hai pooled median |
| Efficiency | S/p của team thực tế. Seq baseline và self baseline có ý nghĩa khác |
| Parallel cost | p×Tp−T_self,1, đơn vị team-giây. Không dùng làm CPU time |
| Weak scaling | T_algo(w,1)/T_algo(pw,p), w=n/p. Relative aggregate throughput=p×weak efficiency |
| Throughput | n/T phần tử đầu vào/s, retention dùng count để báo đầu ra. TN08 báo thêm 16n/T GB/s thập phân |
| Envelope giữa block | [min(Tbase)/max(Tkernel), max(Tbase)/min(Tkernel)], khoảng mô tả |
| Tỷ lệ lợi ích tối ưu | T_variant/T_target tại cùng n,p và block, lớn hơn 1 nghĩa target nhanh hơn |

“Nhanh chắc” yêu cầu cả hai nguồn qua Gap≤25% và CV từng block≤20%, median cùng hướng trong hai block, max median ứng viên nhỏ hơn min median đối chứng, và IQR tách cùng hướng trong mỗi block. So sánh không đạt ngưỡng mô tả này vẫn giữ số đo và mô tả hướng quan sát, không xếp nhóm “thắng chắc”. Aliases giữ cùng nguồn. Không tạo p-value hoặc CI từ 20 rep như 20 lần thử độc lập. [Quy tắc gốc](../docs/UNCERTAINTY_ANALYSIS_PLAN.md) · [Bảng theo nguồn](tables/source_pairs.csv).

## Kết quả chính

| So sánh | Cặp | Median S pooled | S>1 hai block | S<1 hai block | Nhanh chắc | Chậm chắc | Đổi dấu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TN02 >1 luồng vs Seq | 300 | 0.170 | 30 | 245 | 18 | 135 | 25 |
| TN03 >1 luồng vs self | 200 | 0.987 | 95 | 94 | 71 | 32 | 11 |
| TN04 weak p>1 | 48 | 0.099 | 0 | 48 | 0 | 23 | 0 |
| TN05 V5 vs bỏ offset riêng | 9 | 1.436 | 9 | 0 | 6 | 0 | 0 |
| TN07 B khác vs mặc định | 165 | 0.677 | 32 | 106 | 17 | 40 | 27 |
| TN08 scan vs Copy | 65 | 0.669 | 0 | 58 | 0 | 30 | 7 |
| TN09 đóng/gắn trải vs false | 48 | 1.009 | 17 | 8 | 5 | 0 | 23 |
| TN10 Fused vs Par3 | 108 | 1.999 | 108 | 0 | 76 | 0 | 0 |

Fused có median nhanh hơn Par3 ở 108/108 điểm trong cả hai block, 76/108 điểm đạt tiêu chí mạnh. Cải tiến gồm giảm mảng trung gian và lượt truy cập, nhưng mức tăng tốc so với Seq còn tùy n, p và retention. Mô hình byte giải thích hướng cơ chế, còn số đo DRAM hoặc chi phí nhánh cụ thể chưa có. Strong scaling có 100/200 pooled self dưới 1, nên tăng p không đồng nghĩa tăng tốc. Phân tích theo thuật toán tách kết quả khỏi dự đoán Amdahl, cache và băng thông. [TN01–TN10](PER_EXPERIMENT_ANALYSIS.md) · [So sánh thuật toán](ALGORITHM_COMPARISON.md) · [Tối ưu](OPTIMIZATION_ANALYSIS.md).

## Độ bất định

200/1.071 nguồn vượt Gap 25% vẫn nằm trong kết quả chính. Các bài kiểm tra độ nhạy điều kiện cả baseline lẫn target, và kiểm tra thứ hạng chỉ trong nhóm có cùng n,p tương thích. IQR trong process không thay được biến động giữa block. Chênh tự thân của M0 ở TN06, tần suất cửa sổ 8/16 ms và telemetry chỉ hỗ trợ phát hiện giới hạn kiểm chứng, không nhận diện một nguyên nhân host duy nhất. [Báo cáo độ bất định](STABILITY_ANALYSIS.md).

## Kết thúc TN06

Instrumentation và redesign chưa nghiệm thu. Noise Study `EARLY_STOP_FUTILITY` tại phiên 1/6 sau đủ 480 cặp hợp lệ của phiên. Quy tắc predeclared loại D2/D3/D4 do P90 vượt giới hạn ngay phiên đầu. Chưa mở kiểm chứng M3 và không suy ra thời gian từng pha V5. Đây là kết quả nghiên cứu về giới hạn phép đo trong thiết kế hiện có. [Nghiên cứu TN06](TN06_FINAL_STUDY.md).

## Phạm vi và sử dụng

Bảng đo trực tiếp ghi elapsed, output guard và team. Mô hình work/span, traffic logic, đệm kép và vectorization dựa trên source/assembly. Quy kết riêng cache miss, thời gian chờ, từng core vật lý hoặc DRAM vẫn là giả thuyết khi telemetry thiếu. [Giới hạn](THREATS_TO_VALIDITY.md) · [Kế hoạch cập nhật báo cáo](REPORT_UPDATE_PLAN.md).

## Kết quả sau review

TN10 tách cải thiện so Par3 khỏi khả năng vượt Seq và cung cấp timing tuyệt đối theo retention. TN05 tách chuỗi từng bước khỏi đối chứng bỏ một kỹ thuật và so hai implementation gốc. TN02–04 tách efficiency theo baseline và tính throughput weak scaling. TN07 nối mỗi tỷ lệ với K, số thread có input ở tile cuối và footprint logic. [Kết quả cuối](FINAL_RESULTS_SUMMARY.md) · [Biên bản review](FINAL_REVIEW_REPORT.md).
