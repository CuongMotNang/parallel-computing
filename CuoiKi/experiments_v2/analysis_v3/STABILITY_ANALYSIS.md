# Độ bất định và độ nhạy của kết luận

Tập chính dùng đủ 21.420 rep hợp lệ trên 1.071 nguồn. Median, mean, SD mẫu, CV, Q1/Q3 nội suy inclusive, IQR, min/max được tính riêng cho từng block và pooled trực tiếp từ 20 rep. Gap so hai median và signed drift giữ chiều block 2 chia block 1. Khoảng IQR mô tả phân tán trong process, còn khoảng hai median và sensitivity envelope mô tả thay đổi giữa hai block quan sát. Hai block không đủ để làm CI tổng quát cho nhiều máy/ngày. [Thống kê từng cấu hình](tables/logical_timings.csv).

**200/1071 nguồn có Gap >25%** (18.67%). Median Gap toàn lưới 8.39%, P90 nearest rank 39.06%. 142 nguồn có ít nhất một block CV>20%, 166 block vượt CV. Có 772 nguồn thỏa cả Gap lẫn hai CV. Trong 200 nguồn Gap cao, 140 nguồn có median block 2 cao hơn. Gap thấp vẫn có thể đi cùng CV cao. Những điểm này được giữ trong mọi bảng kết quả chính. [Nguồn Gap cao](tables/high_gap_sources.csv) · [Tổng hợp](tables/stability_groups.csv).

| TN sở hữu nguồn | Nguồn | Gap >25% | CV cao ở ít nhất 1 block | Qua cả hai | Gap median | Gap P90 |
| --- | --- | --- | --- | --- | --- | --- |
| TN02 | 444 | 78 | 83 | 308 | 8.52% | 39.18% |
| TN03 | 75 | 18 | 12 | 48 | 10.71% | 58.89% |
| TN05 | 81 | 16 | 6 | 62 | 10.44% | 42.28% |
| TN07 | 165 | 45 | 19 | 109 | 9.20% | 46.27% |
| TN09 | 72 | 19 | 6 | 50 | 10.66% | 40.88% |
| TN10 | 234 | 24 | 16 | 195 | 6.24% | 25.33% |

TN04/TN08 toàn alias nên không tạo cột nguồn sở hữu mới. [Coverage theo TN](tables/coverage_by_TN.csv) ghi tỷ lệ trên yêu cầu logic cho từng TN. Trong nhóm kích thước trên toàn tập nguồn, tỷ lệ cao nhất ở n=2^17 với 16/37. So n/p/B chung toàn tập có hiệu ứng thành phần vì các họ kernel và lưới khác nhau; nên đối chiếu nhóm con từ bảng đầy đủ. Repo xuất cả phân bố theo n, p, B, algorithm, bind và TN với số mẫu mỗi ô. Giá trị B mặc định ở kernel không dùng B là metadata và không phải yếu tố can thiệp. [Phân bố](tables/stability_groups.csv).

![Phân bố Gap theo nguồn độc lập và TN sở hữu](figures/stability.png)

## Các độ lệch lớn

| TN | Kernel | n | p | B | B1 ms | B2 ms | Gap | measure_id |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TN02 | blocked | 2^16 | 16 | 2^15 | 0.538 | 1.391 | 158.58% | V3-TN02-3cce2e2949d5c39cb7fc |
| TN02 | blocked_opt | 2^24 | 4 | 2^15 | 13.392 | 33.174 | 147.71% | V3-TN02-458e05c8f12e48618461 |
| TN02 | copy | 2^16 | 8 | 2^15 | 0.311 | 0.138 | 125.24% | V3-TN02-3117ad4a1fa0a1c378a6 |
| TN02 | blocked_opt | 2^19 | 12 | 2^15 | 0.453 | 1.001 | 121.23% | V3-TN02-67ae6468580e061c6bf9 |
| TN10 | fused | 2^20 | 4 | 2^15 | 0.669 | 1.399 | 109.22% | V3-TN10-5200a1df9cbae3e80aa3 |
| TN03 | blocked | 2^18 | 14 | 2^15 | 1.045 | 0.500 | 108.89% | V3-TN03-8c64ca17b69006581f40 |
| TN02 | copy | 2^18 | 8 | 2^15 | 0.154 | 0.321 | 107.89% | V3-TN02-827ac904d18a2ec3721a |
| TN05 | no_padding | 2^20 | 4 | 2^15 | 0.584 | 1.208 | 106.93% | V3-TN05-a805a00d71d3808fca03 |

Các điểm cực đoan gồm cả Copy và scan, tạo bằng chứng về độ nhạy trong điều kiện đo. Có 140 rep trong cửa sổ 8 ms ±0,15 ms và 27 quanh 16 ms ±0,15 ms. Đây là số đếm mô tả, vì median bình thường của một kernel cũng có thể rơi vào cửa sổ. Tần suất không chứng minh lượng tử scheduler Windows. Telemetry host/guest ở cấp phiên có độ phân giải thô hơn nhiều rep và gồm cả tải của benchmark. Nhật ký hiện tại không có phép đo bộ đếm cache/cycles hay per-rep context switches đủ để định nguyên nhân cho các điểm này. [Cửa sổ timing](tables/timing_windows.csv) · [Audit process](tables/process_audit.csv).

## Thứ hạng hai block

| TN | Phạm vi | Nhóm gốc | Nhóm còn ≥2 kernel | Đổi leader | Mất ≥1 leader ban đầu |
| --- | --- | --- | --- | --- | --- |
| TN02 | all | 72 | 72 | 18 | 0 |
| TN02 | gap_and_cv | 72 | 62 | 5 | 27 |
| TN02 | gap_le_25 | 72 | 70 | 7 | 15 |
| TN03 | all | 45 | 45 | 11 | 0 |
| TN03 | gap_and_cv | 45 | 40 | 3 | 18 |
| TN03 | gap_le_25 | 45 | 45 | 4 | 10 |
| TN10 | all | 108 | 108 | 0 | 0 |
| TN10 | gap_and_cv | 108 | 77 | 0 | 21 |
| TN10 | gap_le_25 | 108 | 88 | 0 | 15 |

TN02/TN03 xếp các scan song song cùng n,p. TN10 so Fused và Par3 cùng n,p,retention. Khi lọc chỉ để kiểm tra độ nhạy, một số nhóm có thể mất leader ban đầu hoặc không còn đủ kernel. Do đó giảm số lần đổi thứ hạng không đồng nghĩa toàn lưới trở nên ổn định hơn. [Nhóm và thứ hạng](tables/ranking_sensitivity.csv) · [Tất cả cặp đảo hướng](tables/ranking_pairs.csv).

## Độ nhạy của speedup và lợi ích

| TN | Baseline/contrast | Kernel | Tập mô tả | Cặp | Median S pooled | Đổi dấu | Gap tỷ lệ >25% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TN03 | self | blocked | all | 40 | 1.000 | 5 | 10 |
| TN03 | self | blocked | gap_le_25 | 30 | 1.329 | 2 | 1 |
| TN03 | self | blocked | gap_and_cv | 22 | 1.464 | 2 | 0 |
| TN05 | drop_private_offsets | v5 | all | 9 | 1.436 | 0 | 4 |
| TN05 | drop_private_offsets | v5 | gap_le_25 | 8 | 1.430 | 0 | 3 |
| TN05 | drop_private_offsets | v5 | gap_and_cv | 6 | 1.333 | 0 | 2 |
| TN09 | bind_false | blocked_opt | all | 24 | 0.974 | 12 | 10 |
| TN09 | bind_false | blocked_opt | gap_le_25 | 14 | 0.988 | 5 | 3 |
| TN09 | bind_false | blocked_opt | gap_and_cv | 13 | 0.999 | 5 | 3 |
| TN10 | fused_vs_par3 | fused | all | 108 | 1.999 | 0 | 23 |
| TN10 | fused_vs_par3 | fused | gap_le_25 | 88 | 1.984 | 0 | 7 |
| TN10 | fused_vs_par3 | fused | gap_and_cv | 77 | 1.989 | 0 | 7 |

Tập Gap≤25% đòi cả hai đầu của cặp qua Gap. Tập Gap/CV còn đòi CV≤20% trong từng block ở cả hai đầu. Các điểm này được chọn từ dữ liệu hiện có, vì vậy median khác nhau có thể do đổi thành phần mẫu. Với Blocked self, median nhạy với việc giữ điểm Gap cao. Với lợi ích Fused/Par3, hướng giữ nguyên từ toàn lưới tới các tập con dù tỷ lệ từng điểm có thể dịch đáng kể. Nhóm private offsets giữ cùng hướng nhưng mức median thay đổi qua tập con. Vì tỷ lệ giữa hai thời gian có thể dao động dù từng thời gian qua Gap, báo `ratio_gap`, hai S và sensitivity envelope song song. [Độ nhạy toàn bộ chỉ số](tables/sensitivity.csv) · [Cặp và envelope](tables/matched_ratios.csv).

## Phân loại kết hợp và kiểm toán quy tắc so sánh

| Gap >25% | Có block CV >20% | Số nguồn | Tỷ lệ / 1.071 |
| --- | --- | --- | --- |
| Không | Không | 772 | 72.08% |
| Không | Có | 99 | 9.24% |
| Có | Không | 157 | 14.66% |
| Có | Có | 43 | 4.01% |

Gap đạt ở (772+99)/1.071 = **81,33%**. Đạt đồng thời Gap/CV ở 772/1.071 = **72,08%**. CV dùng SD mẫu chia mean theo block và nguồn đạt CV khi cả hai block đạt. Mẫu số là nguồn độc lập theo `measure_id`. Cả 200 nguồn vượt Gap vẫn tham gia các bảng pooled, block và so sánh chính. Mẫu số lát Gap/CV là **cặp** có cả baseline lẫn target đạt tiêu chí. [Tái phân loại](tables/gap_cv_classes.csv) · [Cột Gap/CV đầu vào](tables/source_pairs.csv).

Hướng là `S=T_baseline/T_target`, nên trên 1 có lợi cho target. Nhanh chắc yêu cầu hai nguồn đạt Gap/CV, median target lớn nhất nhỏ hơn median baseline nhỏ nhất giữa hai block, và `Q3_target < Q1_baseline` trong từng block. Chậm chắc đổi chỗ target và baseline. Dấu bằng không đạt tách. Vùng IQR là phân vị 25–75% của 10 rep trong process. Dải giữa hai tỷ lệ khớp lịch là `[min(S1,S2),max(S1,S2)]`. Sensitivity envelope trong CSV là `[min(T_baseline)/max(T_target),max(T_baseline)/min(T_target)]` khi cho phép ghép chéo median. Cả hai là phạm vi mô tả. [Kiểm tra bằng raw](scripts/review_metrics.py) · [Tỷ lệ và ratio_lo/ratio_hi](tables/matched_ratios.csv).

Fused/Par3 giữ cùng hướng ở 108/108 cặp. Lát Gap giữ 88/108, median pooled đổi từ 1,999× thành 1,984×. Lát Gap/CV giữ 77/108, median 1,989×. Cả ba giữ nguyên 76 thắng chắc. V5/Blocked-opt gốc có median 0,971× toàn lưới và 1,055× trên lát Gap/CV (6/9), cùng một thắng chắc. Các lát hậu kiểm mô tả độ nhạy và không thay kết quả chính. [Mẫu số và kết quả theo lát](tables/sensitivity.csv).
