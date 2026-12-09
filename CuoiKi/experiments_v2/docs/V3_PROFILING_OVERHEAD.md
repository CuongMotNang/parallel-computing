# Hiệu chỉnh overhead TN06

[20261209T020637Z-v3-profiling-11c5fc35](../runs/20261209T020637Z-v3-profiling-11c5fc35/manifest.json). V5/instrumented tại n=2^20, B=32768, p=4/16; block 1 A–B, block 2 B–A trong từng p, 10 rep và hai warm-up/lượt. Tổng 8 process, 80 rep, 16 warm-up. Đầu ra/team/RAM/paging/toàn vẹn đều qua guard kỹ thuật.

| p | Block | V5 median µs | Instrumented median µs | H | CV V5 | CV inst |
|---|---|---|---|---|---|---|
| 4 | 1 | 690.522 | 819.604 | 18.69% | 27.06% | 22.83% |
| 4 | 2 | 643.122 | 775.744 | 20.62% | 15.68% | 22.99% |
| 4 | gate | Gap V5 7.37% | Gap inst 5.65% | ΔH 1.93% | chưa phân giải |  |
| 16 | 1 | 938.267 | 791.449 | -15.65% | 10.03% | 18.08% |
| 16 | 2 | 1063.607 | 989.077 | -7.01% | 11.73% | 10.17% |
| 16 | gate | Gap V5 13.36% | Gap inst 24.97% | ΔH 8.64% | chưa phân giải |  |

Gate cục bộ p=4: CHƯA PHÂN GIẢI; p=16: CHƯA PHÂN GIẢI. Điều kiện đã phê duyệt: hai Gap≤25%, CV từng block≤20%, H1/H2 không âm và |H1−H2|≤10 điểm phần trăm. Kết quả chỉ có giá trị tại các tọa độ đã đo. **TN06 toàn bộ 15 cấu hình chưa nghiệm thu; không chặn 1.071 nguồn combined.** Không đo lại để tìm overhead thuận lợi.

Không kết luận định lượng tỷ lệ thời gian các pha, không trừ overhead trung bình khỏi kernel/pha. Wall-time chính nằm trong [statistics](../runs/20261209T020637Z-v3-profiling-11c5fc35/summary/statistics.csv); phase logs theo thread nằm riêng trong `attempts/*/*/*/result.json`. Các phase dùng omp_get_wtime trên từng thread, là thời gian tường theo thread, không phải CPU time; tổng phase thread không bằng wall-time kernel. Ghép chỉ số rep giữa hai process chỉ là mô tả, không là cặp đồng thời. Chưa có phép đo riêng chi phí mỗi lời gọi timer; H là overhead tổng instrumentation quan sát được.
