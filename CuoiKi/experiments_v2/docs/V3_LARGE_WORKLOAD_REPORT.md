# Xác nhận workload lớn V3

PASS kỹ thuật — [20261209T020122Z-v3-large-a0e09c94](../runs/20261209T020122Z-v3-large-a0e09c94/manifest.json). Đúng một nhóm đã khóa, seed lịch 2026121011/2026121012: Copy/Blocked/Blocked-opt/Blelloch × n=2^23,2^26 × p=4,12,14,16. 32 nguồn độc lập, 64 đơn vị được chấp nhận, 640 rep, 128 warm-up. Không chạy lại để cải thiện Gap/CV.

Tất cả process exit 0, đúng đầu ra/team; đầy đủ rep, hash/provenance, không timeout, không major fault timed, không thay đổi swap counters. RAM khả dụng trước cấp phát thấp nhất 6.784 GiB; peak RSS process lớn nhất 1.502 GiB. Tổng elapsed 64 process thực tế 81.902 giây; đây chưa bao gồm TN01/build/sampler startup. Nguồn chi tiết: [attempts](../runs/20261209T020122Z-v3-large-a0e09c94/attempts), [coverage](../runs/20261209T020122Z-v3-large-a0e09c94/summary/coverage.json), [thống kê](../runs/20261209T020122Z-v3-large-a0e09c94/summary/statistics.csv), [raw](../runs/20261209T020122Z-v3-large-a0e09c94/summary/raw.csv).

2/32 cặp có Gap>25%; giữ toàn bộ dữ liệu. Gap/CV là chỉ báo diễn giải, không là gate 32/32. Hai block cùng host không chứng minh độ ổn định nhiều ngày/máy. Không suy từ nhóm này rằng đủ RAM/timing cho n=2^27 hoặc Par3.

| Kernel | n | p | M1 ms | M2 ms | Gap | CV1 | CV2 |
|---|---|---|---|---|---|---|---|
| copy | 8388608 | 4 | 5.609 | 6.381 | 13.8% | 7.5% | 10.3% |
| copy | 8388608 | 12 | 5.766 | 6.066 | 5.2% | 6.5% | 4.4% |
| copy | 8388608 | 14 | 5.519 | 6.516 | 18.1% | 7.3% | 6.5% |
| copy | 8388608 | 16 | 5.198 | 4.972 | 4.6% | 3.2% | 3.5% |
| copy | 67108864 | 4 | 37.498 | 36.299 | 3.3% | 11.0% | 6.3% |
| copy | 67108864 | 12 | 41.424 | 43.700 | 5.5% | 6.1% | 5.6% |
| copy | 67108864 | 14 | 42.052 | 45.692 | 8.7% | 3.9% | 13.6% |
| copy | 67108864 | 16 | 43.323 | 38.116 | 13.7% | 4.1% | 8.4% |
| blocked | 8388608 | 4 | 7.106 | 10.245 | 44.2% | 3.5% | 9.8% |
| blocked | 8388608 | 12 | 7.798 | 7.749 | 0.6% | 4.9% | 4.1% |
| blocked | 8388608 | 14 | 7.489 | 8.849 | 18.1% | 132.2% | 7.9% |
| blocked | 8388608 | 16 | 7.094 | 8.823 | 24.4% | 3.2% | 7.4% |
| blocked | 67108864 | 4 | 57.415 | 63.640 | 10.8% | 3.7% | 6.4% |
| blocked | 67108864 | 12 | 57.446 | 54.923 | 4.6% | 4.9% | 2.1% |
| blocked | 67108864 | 14 | 57.447 | 62.837 | 9.4% | 5.1% | 5.5% |
| blocked | 67108864 | 16 | 57.369 | 59.538 | 3.8% | 4.9% | 16.1% |
| blocked_opt | 8388608 | 4 | 7.426 | 11.746 | 58.2% | 21.3% | 4.9% |
| blocked_opt | 8388608 | 12 | 7.810 | 9.152 | 17.2% | 4.9% | 7.0% |
| blocked_opt | 8388608 | 14 | 8.074 | 9.161 | 13.5% | 6.2% | 6.5% |
| blocked_opt | 8388608 | 16 | 7.421 | 8.353 | 12.6% | 2.4% | 3.6% |
| blocked_opt | 67108864 | 4 | 60.872 | 61.853 | 1.6% | 13.3% | 10.5% |
| blocked_opt | 67108864 | 12 | 61.117 | 59.132 | 3.4% | 13.8% | 2.6% |
| blocked_opt | 67108864 | 14 | 59.991 | 70.148 | 16.9% | 15.4% | 14.0% |
| blocked_opt | 67108864 | 16 | 65.391 | 63.309 | 3.3% | 6.2% | 2.6% |
| blelloch | 8388608 | 4 | 65.355 | 63.062 | 3.6% | 21.6% | 5.6% |
| blelloch | 8388608 | 12 | 68.366 | 74.490 | 9.0% | 30.0% | 8.9% |
| blelloch | 8388608 | 14 | 66.403 | 57.522 | 15.4% | 9.9% | 2.1% |
| blelloch | 8388608 | 16 | 60.011 | 65.490 | 9.1% | 7.7% | 26.9% |
| blelloch | 67108864 | 4 | 469.937 | 456.533 | 2.9% | 8.3% | 6.4% |
| blelloch | 67108864 | 12 | 450.274 | 460.823 | 2.3% | 6.4% | 3.0% |
| blelloch | 67108864 | 14 | 464.776 | 521.848 | 12.3% | 4.1% | 8.2% |
| blelloch | 67108864 | 16 | 442.968 | 450.961 | 1.8% | 4.3% | 4.5% |

![Hai median và IQR; vạch đỏ là Gap cao](../runs/20261209T020122Z-v3-large-a0e09c94/summary/uncertainty.png)

Không dùng một pooled median để xếp hạng khi Gap cao. Áp dụng toàn bộ quy tắc so sánh bảo thủ trong UNCERTAINTY_ANALYSIS_PLAN.md. Nhiệt độ/xung/migration và ánh xạ P/E host chưa đủ bằng chứng; telemetry chỉ mô tả đồng thời.
