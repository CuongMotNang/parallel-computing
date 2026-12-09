"""Write a new technical evidence note; never edits the final coursework report."""
from pathlib import Path
import sys,json,shutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import v3
from storage import read_json,write_json,digest

case=ROOT/'tn06_reviews'/sys.argv[1]
dec=read_json(case/'decision.json');results=read_json(case/'confirmation-results.json')
timer=read_json(case/'timer-summary.json');assembly=read_json(case/'assembly-summary.json')
equiv=read_json(case/'binary-equivalence.json');telemetry=read_json(case/'telemetry-comparison.json')
rid=dec['run_id'];root,m=v3.existing(rid)
v3.verify(root,m)
assert read_json(case/'preservation.json')['combined_sha256_unchanged']
out=[]
for label,items in [('Trước',results['old_outcomes']),('Xác nhận mới',results['outcomes'])]:
    for r in items:
        out.append([label,r['p'],f"{r['H'][0]:.2%}",f"{r['H'][1]:.2%}",
                    f"{r['gaps']['v5']:.2%}",f"{r['gaps']['instrumented']:.2%}",
                    f"{max(r['cvs'].values()):.2%}",'; '.join(k for k,v in r['checks'].items() if not v) or 'PASS'])
def table(headers,rows):return '| '+' | '.join(headers)+' |\n|'+'|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
timerrows=[[r['p'],f"{r['median_wall_ns_per_call']:.2f}",f"{r['median_thread_cpu_ns_per_call']:.2f}",
            f"{r['min_wall_ns_per_call']:.2f}–{r['max_wall_ns_per_call']:.2f}",r['added_calls_per_thread_at_n20'],
            f"{r['approximate_local_timer_ns']/1000:.3f}"] for r in timer]
asmrows=[[k,v['instructions'],v['timer_call_sites'],v['barrier_call_sites'],v['stack_references']] for k,v in assembly['functions'].items()]
cpurows=[[r['label'],f"{r.get('host_cpu_min',float('nan')):.1%}",f"{r.get('host_cpu_median',float('nan')):.1%}",
          f"{r.get('host_cpu_max',float('nan')):.1%}"] for r in telemetry]
collection=read_json(case/'tn06-collection.json') if (case/'tn06-collection.json').exists() else None
scope=read_json(case/'scope-decision.json') if (case/'scope-decision.json').exists() else None
final='GO — 15 TN06 đã thu thập và verify' if collection else 'NO-GO — TN06 chưa nghiệm thu; không chạy 15 cấu hình chính thức'
finaldec=dict(decision=final,local_confirmation_passed=dec['local_confirmation_passed'],
              scope_validation=scope,official_collection=collection,criteria_unchanged=True,
              combined_unchanged=True,final_coursework_report_untouched=True,no_commit_or_push=True)
write_json(case/'final-decision.json',finaldec)
report=f'''# TN06 — xác nhận tiếp sau Combined V3

**{final}.** Đây là hồ sơ kỹ thuật mới, không sửa báo cáo cuối kỳ, protocol, gate hoặc ma trận cũ. Không sửa/rerun 1.071 nguồn Combined. Không đo lại để tìm PASS.

## Giao thức và nguồn bằng chứng

Yêu cầu người dùng cho phép một lượt xác nhận mới sau Combined. [Kế hoạch khóa trước đo](confirmation-plan.json) và [SHA kế hoạch](plan-seal.json). Giữ mọi tiêu chí: Gap V5/instrumented ≤25%, CV mỗi block của cả hai ≤20%, H1/H2 không âm, |H1−H2|≤0,10. Không có ngưỡng overhead tuyệt đối bổ sung, không bỏ rep hoặc chọn attempt theo tốc độ.

Run mới [{rid}](../../runs/{rid}/manifest.json): n=2^20, B=32768, p=4/16; hai block A–B/B–A, 10 rep, hai warm-up mỗi process; tổng 8 process, 80 rep, 16 warm-up. OMP_WAIT_POLICY=PASSIVE, OMP_PROC_BIND=spread, OMP_PLACES=threads, data seed 2026, GCC 15.2.0 và flags cũ. Không dùng Combined hoặc run trước làm baseline của run mới. Chỉ đối chiếu các quyết định giữa hai phiên; không pooled chung.

Fresh build và TN01: {read_json(root/'tests/legacy.json')['summary']}; {read_json(root/'tests/extended.json')['summary']}. Tất cả 8 measure/block được chấp nhận kỹ thuật, đủ rep dương, đúng output/team, không paging/major fault timed. [Thống kê](confirmation-statistics.csv) có median/min/max/mean/Q1/Q3/IQR/SD/CV per-block và pooled; [raw](../../runs/{rid}/summary/raw.csv), [attempts](../../runs/{rid}/attempts), [stdout kiểm chứng](confirmation-console.log). Không dùng chỉ số Gap/CV như điều kiện loại rep kỹ thuật.

## Quyết định theo ngưỡng đã khóa

{table(['Phiên','p','H1','H2','Gap V5','Gap inst','CV block lớn nhất','Điều kiện không đạt'],out)}

H là tỷ lệ median hai process trong cùng block, không là cặp đo đồng thời. Dấu âm không chứng minh instrumentation có chi phí âm; nó cho thấy so sánh này chưa tách được chi phí thêm khỏi các khác biệt codegen/thời điểm đo. Dù Gap có thể đạt, CV hoặc H âm vẫn làm gate overhead thất bại. Toàn bộ rep hợp lệ được giữ lại. [Kết quả máy đọc](confirmation-results.json), [quyết định cuối](final-decision.json).

Nếu chỉ local pass, cần xác nhận từng tọa độ ngoài n=2^20,p=4/16 trước khi cho phép đủ 15 TN06. Không suy rộng từ hai p sang n lớn hơn. {'Có xác nhận mở rộng: xem scope-decision.json.' if scope else 'Không chạy xác nhận mở rộng/15 TN06 khi local gate không đạt.'}

## V5/instrumented và tác động của timer

Hai hàm dùng cùng `src/tiled.inc`: TILING/PADDED/EXPLICIT_SIMD/PRIVATE_OFFSETS/DOUBLE_BUFFER đều bằng 1; chỉ PROFILE đổi 0→1. Không phát hiện khác biệt thuật toán ở các macro này; instrumented thêm timer/cộng dồn/ghi phase. Binary fresh build mới {'trùng' if equiv['binaries_equal'] else 'khác'} SHA-256 với lượt trước: [binary-equivalence.json](binary-equivalence.json). Vì vậy {'không có thay đổi binary giữa hai phiên' if equiv['binaries_equal'] else 'cần xét thêm khác biệt binary'} khi đối chiếu biến động.

{table(['Worker assembly','Số instruction tĩnh','Call-site timer','Call-site barrier','Tham chiếu stack'],asmrows)}

[Disassembly đầy đủ](binary-disassembly.txt), [tóm tắt](assembly-summary.json). Hai worker có mã máy khác do instrumentation; số instruction tĩnh không là số instruction thực thi hay bằng chứng nhân quả về chi phí. Đặt timer sát barrier còn làm thay đổi thời điểm các thread đến barrier.

Số call-site barrier tĩnh 2 so với 1 không có nghĩa V5 thực hiện gấp đôi barrier mỗi tile. Mẫu nguồn của cả hai có một barrier mỗi tile; các đường điều khiển do compiler sinh cần được phân biệt với số lần thực thi động. Không dùng bảng đếm tĩnh này để quy kết một khác biệt thuật toán.

Chẩn đoán timer riêng: một process cho mỗi p, ba batch ×100.000 lời gọi/thread, warm-up timer 1.000 lời gọi/thread, cùng PASSIVE/spread. Không đưa vào rep kernel hoặc nghiệm thu. Chi phí dưới đây bao gồm vòng lặp/cộng dồn, không phải phép tách hoàn hảo chi phí timer trong kernel.

{table(['p','Wall ns/call median','Thread CPU ns/call median','Wall ns/call min–max','Call thêm/thread tại n20','Ước tính µs/thread'],timerrows)}

Instrumented có 5 lời gọi/tile/thread + 2 lời gọi/thread ngoài vòng tile; tile=32768×p. Tại n=2^20, p=4 có 8 tile và 42 call/thread; p=16 có 2 tile và 12 call/thread. Ước tính cô lập này không bao gồm codegen, timer contention, lịch CPU hay ảnh hưởng đến barrier và không được trừ khỏi số đo pha/kernel. [Nguồn probe](timer_probe.c), [provenance](timer-provenance.json), [số đo](timer-summary.json).

Chi phí cô lập khoảng 1,024 µs/thread (p4) và 0,346 µs/thread (p16) nhỏ so với thay đổi median kernel quan sát được. Đây không phải phép tách cộng tính của overhead: chưa có cơ sở quy toàn bộ biến động cho bản thân lời gọi timer, hay lấy hiệu giữa hai con số để định lượng scheduler/codegen. Số tile nhiều hơn ở p4 chỉ là một cơ chế có thể khuếch đại tác động, chưa là bằng chứng nhân quả độc lập.

## Điều quan sát được và giới hạn xác định nguyên nhân

{table(['Phiên telemetry','CPU Windows min','median','max'],cpurows)}

CPU Windows bao gồm benchmark và sampler, không riêng tải nền. [Telemetry so sánh](telemetry-comparison.json) giữ loadavg/cgroup/sampler overhead cùng ứng viên xung/nhiệt guest. Độ phân giải telemetry không đủ gán nguyên nhân cho từng rep cỡ dưới vài ms. Không có trace đầy đủ của host scheduler, tần số, nhiệt độ hoặc ánh xạ P/E-core; không kết luận WSL/Windows hay timer là nguyên nhân duy nhất. [PMU probe](pmu-probe.log) và [khả dụng](pmu-availability.json) ghi giới hạn đo tại phiên này.

Trong telemetry lưu được, quota CPU là `max 100000` và bộ đếm throttling không tăng; không có bằng chứng quy biến động cho cgroup throttling. CPU Windows median phiên mới thấp hơn phiên trước nhưng p4 vẫn không đạt, nên không thể giải thích PASS/FAIL chỉ bằng mức sử dụng CPU tổng. PMU probe mở được software task-clock, nhưng hardware cycles/instructions/cache-misses không khả dụng (errno=2); không có số đếm phần cứng để phân rã thêm tác động cache/codegen.

Các yếu tố có bằng chứng trực tiếp: thêm lời gọi timer theo số tile, thay đổi codegen worker và thời gian pha chứa cả chờ/lập lịch. Những yếu tố chỉ là giả thuyết chưa phân tách: host preemption, clock/tần số, cache và thread placement trên phần cứng host. CV/Gap/H giữa hai phiên cho thấy giới hạn phân giải của so sánh, không nhận diện duy nhất nguồn nhiễu.

`omp_get_wtime` là thời gian tường theo thread. `barrier` gồm chờ đồng bộ/lập lịch cùng sai số timer, không chỉ CPU làm việc. `offset` còn chứa các phép cập nhật bộ đếm instrumentation sau barrier. `thread elapsed` bắt đầu sau khi vào vùng song song và kết thúc trước ghi phase; wall kernel còn gồm vào/ra vùng song song. Không cộng phase/thread rồi coi đó là tỷ lệ của wall kernel. [Phase chẩn đoán](phase-diagnostics.csv) được lưu riêng, không đưa ra tỷ lệ pha định lượng.

## Hướng khắc phục đề xuất, chưa áp dụng vào giao thức V3

1. Giữ NO-GO hiện tại, không lặp thêm cùng phép đo chỉ để tìm H dương/CV thấp. Các TN khác đã hoàn thành không phụ thuộc TN06.
2. Nếu cần kết quả pha định lượng, thiết kế một giao thức instrumentation mới có đối chứng codegen và hiệu chỉnh theo từng n/p, có thể lấy mẫu timer ít tile hơn để giảm số lời gọi đã đếm được. Đổi cách lấy mẫu phải mang phiên bản mới; không thay âm thầm các số đo V3.
3. Tách thời gian hoạt động CPU của thread khỏi thời gian tường/chờ bằng các phép đo chẩn đoán riêng; xác minh chi phí của chúng trước khi dùng. Không biến thời gian barrier hiện tại thành CPU utilization.
4. Nếu có host ít cạnh tranh hoặc Linux native, thực hiện một chiến dịch kiểm chứng riêng với nguyên các gate trước khi kết luận môi trường đó giải quyết được vấn đề. Không gộp baseline giữa môi trường/Run ID và không thay rep Combined.
5. Chỉ sau khi hiệu chỉnh đạt tại toàn bộ phạm vi cần diễn giải mới thu thập riêng 15 TN06 theo hai lịch V3 và verify. Không hạ CV/Gap/H hoặc trừ overhead trung bình để ép nghiệm thu.

## Bảo toàn dữ liệu và hồ sơ

[Inventory Combined trước](combined-before-sha256.json); [receipt bảo toàn](preservation.json). Hash mọi file Combined giữ nguyên; nguồn, protocol/gate/ma trận cũ giữ nguyên. Báo cáo cuối kỳ không bị sửa. Không commit/push. Toàn bộ bằng chứng mới ở thư mục này và Run ID xác nhận; [SHA-256](SHA256SUMS.txt).
'''
(case/'TN06_FOLLOWUP_REPORT.md').write_text(report,encoding='utf-8')
snap=case/'tool-snapshot';snap.mkdir(exist_ok=True)
for name in ('tn06_followup.py','tn06_diagnostics.py','tn06_scope.py','tn06_report.py'):
    shutil.copyfile(ROOT/'tools_v3'/name,snap/name)
write_json(case/'artifact-references.json',dict(confirmation_run=rid,source_manifest_sha256=digest(root/'manifest.json'),
           source_build_sha256=digest(root/'build.json'),old_run='20261209T020637Z-v3-profiling-11c5fc35',
           combined='20261209T021743Z-v3-combined-c26893a2'))
paths=[p for p in sorted(case.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt']
(case/'SHA256SUMS.txt').write_text(''.join(f'{digest(p)}  {p.relative_to(case).as_posix()}\n' for p in paths))
print(final)
print(case/'TN06_FOLLOWUP_REPORT.md')
