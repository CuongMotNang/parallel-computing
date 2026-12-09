# Kế hoạch phân tích độ bất định cho đề xuất V3

**Chờ phê duyệt cùng giao thức V3.** Đối tượng phân tích là thời gian các kernel trong điều kiện thực thi đã ghi nhận, với hai block cách nhau bởi lịch cấu hình xáo trộn độc lập. Mỗi block có 10 rep hợp lệ, hai warm-up, cùng input/predicate và số luồng thực tế. Bộ dữ liệu cũ là căn cứ thiết kế và không được gộp vào pooled statistics V3.

## Thống kê và đơn vị quan sát

Với thời gian t[b,r] >0, b=1,2 và r=0…9:

- M[b] là median của 10 rep block b. Pooled median là median của toàn bộ 20 rep, tính trực tiếp. Không dùng trung bình hai median để thay pooled median.
- Mỗi block và pooled đều có mean, min/max, Q1/Q3, IQR, SD mẫu, CV=SD/mean. Quartile dùng nội suy inclusive theo công cụ hiện tại. Lưu nguyên số giây trước khi đổi đơn vị.
- Gap=max(M[1],M[2])/min(M[1],M[2])−1; thêm drift có dấu M[2]/M[1]−1 để biết chiều thay đổi. Ghi quality flag gap_over_25 cùng cv_over_20 cho từng block và pooled. Ngưỡng CV20 là mô tả bổ sung được định trước.
- Rep là các phép đo lặp trong cùng tiến trình/block; hai block là hai đơn vị quan sát theo lịch. Các alias không tăng kích thước mẫu. Hai block trên cùng host không đủ để ước lượng phân bố hiệu năng trên nhiều máy hoặc nhiều ngày.

Coverage phải tách logical request, independent measure và measure/block. Với một block thiếu, vẫn xuất thống kê của block còn lại và trạng thái incomplete. Chỉ tính pooled đủ 20 và Gap khi cả hai block hoàn chỉnh. Tỷ lệ Gap≤25% dùng mẫu số các cặp đầy đủ; đồng thời báo số cặp thiếu trên tổng kế hoạch để tránh che lấp thiếu dữ liệu.

## Quy tắc diễn giải định trước

| Tình trạng | Cách trình bày và giới hạn |
|---|---|
| Hai block hợp lệ, Gap≤25%, CV từng block≤20% | Mô tả là có độ lặp lại phù hợp với các chỉ báo đã định trong phiên đo. Báo cả pooled và hai median block; vẫn kiểm tra điều kiện khi so sánh hai kernel. |
| Gap≤25% nhưng một block CV>20% | Median giữa block gần nhau nhưng rep có phân tán lớn. Trình bày IQR/SD/CV và tránh kết luận “ổn định” chỉ dựa vào Gap. |
| Gap>25% | Đánh dấu nhạy với block, giữ cả 20 rep. Có thể báo pooled để mô tả tập dữ liệu, đồng thời ưu tiên hai median và Gap để thấy drift. Không dùng một giá trị pooled đơn lẻ làm căn cứ xếp hạng. |
| Lỗi correctness, team, paging hoặc dữ liệu thiếu | Ghi lỗi kỹ thuật hoặc incomplete theo nguyên nhân, không suy ra chậm/nhanh từ một lần thử chưa hợp lệ. Giữ số đo/log cách ly trong hồ sơ. |

Không loại outlier hợp lệ bằng IQR, z-score hoặc ngưỡng thời gian. Một rep gần 8/16 ms giữ nguyên trong mẫu và được gắn mô tả tần suất, dùng cửa sổ ±0,15 ms đã có. Tải host và context switch được đối chiếu theo timestamp, phù hợp độ phân giải của telemetry. Tương quan chỉ gợi ý giả thuyết. Thiếu xung, nhiệt độ, migration trace hoặc ánh xạ host thì ghi thiếu và giới hạn kết luận.

## So sánh thời gian, speedup và lợi ích tối ưu

Tính tỷ lệ median theo từng block bằng baseline cùng block, cùng n, dữ liệu, policy và timing scope phù hợp. Pooled speedup là tỷ lệ hai pooled median. Có hai loại speedup TN03: Seq/algorithm(p) và algorithm(1)/algorithm(p). Efficiency chia p thực tế. Chưa có baseline hợp lệ thì để thiếu, không kéo baseline của run cũ vào.

Một kết quả có thể được mô tả là “A nhanh hơn B nhất quán trong phiên đo” khi đồng thời:

1. A và B đủ dữ liệu hai block, đều đáp ứng Gap≤25% và CV từng block≤20%.
2. Median A nhỏ hơn median B ở cả hai block.
3. **max(M_A[1],M_A[2]) < min(M_B[1],M_B[2])**, và IQR của A nằm hoàn toàn dưới IQR của B trong từng block.

Điều kiện 3 là tiêu chí mô tả bảo thủ được đề xuất trước khi chạy, không phải kiểm định thống kê hoặc khoảng tin cậy. Không đạt đủ thì báo khoảng tỷ lệ theo hai block, pooled ratio và ghi “chưa phân định chắc chắn thứ hạng”. Khi một kernel có Gap>25%, có thể nêu hướng chênh lệch quan sát được nhưng không kết luận lợi ích tối ưu bền vững. Tránh chọn ra một “winner” từ hàng trăm cấu hình chỉ vì median thấp nhất.

Khoảng mô tả độ nhạy speedup có thể dùng [min(M_baseline)/max(M_algo), max(M_baseline)/min(M_algo)] bên cạnh hai tỷ lệ cùng block. Hai đầu này ghép cực trị giữa block nên chỉ phản ánh phạm vi mô tả, không là xác suất hoặc CI. Không coi 20 rep là 20 lần thử độc lập hoàn toàn để đưa p-value hoặc bootstrap CI hẹp cho hiệu năng hệ thống. Với chỉ hai block, suy luận nhiều phiên và tương tác host chưa được nhận diện đầy đủ.

## Áp dụng vào TN01–TN10

- **TN01:** báo số ca gốc/mở rộng và các kiểm tra đầu ra của chiến dịch. Tính đúng là điều kiện chấp nhận dữ liệu, không phân hạng theo timing test.
- **TN02:** vẽ hai đường median block và pooled; biểu diễn IQR. Điểm hòa vốn chắc hơn cần Seq và kernel thỏa tiêu chí so sánh ở cả hai block. Nếu dấu thắng/thua đổi hoặc Gap cao, ghi khoảng n có kết quả chưa phân định, không nội suy một điểm duy nhất.
- **TN03:** giữ mọi p gồm 12/14/16; đối chiếu cùng n. Báo hai loại speedup, efficiency, throughput và tỷ lệ theo block. Không gọi “scaling tốt” chỉ vì nội tại tăng khi kernel vẫn thua Seq hoặc khi chất lượng cặp thấp.
- **TN04:** dùng T_algo(workload,1)/T_algo(workload,p) trong từng block. Dữ liệu nguồn dùng chung với TN02 vẫn có đúng một tập rep nguồn, được gắn per_thread để phân tích.
- **TN05:** V5/gốc và các cặp ablation theo tiêu chí trên. SIMD hiện là đối chứng pragma khi compiler tự vector hóa cả hai phía; padding có thể đổi cả layout/codegen; offset và double buffer đi cùng giao thức barrier hợp lệ. Chỉ gán tác động đúng với thay đổi thực tế, đối chiếu assembly của build V3.
- **TN06:** báo wall-time riêng, thread-time riêng và timer overhead. Nếu chưa đủ điều kiện bên dưới, giữ phần này như chẩn đoán hoặc ghi chưa nghiệm thu định lượng.
- **TN07:** giữ toàn bộ B; báo tập B có thời gian chưa phân biệt được thay vì buộc chọn một B tối ưu. Có thể đánh dấu median thấp nhất mô tả kèm cờ chất lượng và cả hai block.
- **TN08:** hiệu dụng 16n/T và mô hình byte tách khỏi DRAM. Copy là mốc cùng block/n/p/policy. Khi nguồn Copy hoặc kernel có chất lượng thấp, tỷ lệ vẫn xuất nhưng diễn giải có điều kiện.
- **TN09:** cố định wait PASSIVE, so false/close/spread. Ghi affinity guest và kiểm tra mask. Policy nhanh hơn trong WSL2 không xác minh vị trí P-core/E-core.
- **TN10:** dùng input và predicate giống nhau giữa các phiên bản cùng tọa độ, đối chiếu count và thứ tự. Báo thời gian và count tại đủ sáu tỷ lệ. Mốc Seq cũng có hai block với cùng seed.

## Nghiệm thu overhead TN06 riêng

Đo V5 và instrumented tại n=2^20, p=4/16, B mặc định, hai block A–B/B–A, 10 rep và hai warm-up. Báo H[b]=M_instrumented[b]/M_V5[b]−1, cùng min/max và IQR/SD/CV của hai tập. Nếu ghép cùng chỉ số rep giữa hai tiến trình, ghi đó là so sánh mô tả theo chỉ số, chưa phải cặp đo cùng thời điểm.

Đề xuất cho phép diễn giải overhead định lượng chỉ khi cả V5 và instrumented có Gap≤25%, CV từng block≤20%, hai H[b] cùng không âm và chênh hai H[b] tối đa 0,10 (10 điểm phần trăm). Nếu không đủ điều kiện, ghi “chưa phân giải được overhead” và giữ TN06 chưa nghiệm thu. Đây là ngưỡng mới cần phê duyệt trước lượt đo. Không trừ một overhead bình quân khỏi các pha hoặc thời gian kernel khác. Số đo overhead đạt tại hai p này cũng chỉ xác nhận phạm vi đó, không tự xác nhận các n lớn hơn.

## Biểu đồ và báo cáo

Xuất bảng per-block và pooled kèm quality flags, coverage và missing reasons. Biểu đồ ưu tiên hai median block, IQR và nhãn điểm vượt Gap, giữ thang và đơn vị nhất quán. Phần kết quả báo hiệu năng theo policy, phần thảo luận nêu biến động và giới hạn. Hồ sơ V1/V2 có trạng thái NO-GO riêng; V3 được đánh giá theo mục tiêu nghiên cứu đã phê duyệt và các kiểm tra kỹ thuật nghiêm ngặt.
