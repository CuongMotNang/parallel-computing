"""Generate delivery documents from verified V3 evidence; never starts a campaign."""
import sys,json,math
from pathlib import Path
from statistics import mean,median
ROOT=Path('/mnt/c/Users/Cuongdz/parallel-computing/CuoiKi/experiments_v2')
sys.path.insert(0,str(ROOT/'scripts'))
import v3
from storage import read_json,write_json,digest

smoke,large,profile=sys.argv[1:4]
sr,sm=v3.existing(smoke); lr,lm=v3.existing(large); pr,pm=v3.existing(profile)
sf=v3.verify(sr,sm); lf=v3.verify(lr,lm); pf=v3.verify(pr,pm)
assert read_json(sr/'runner-verification.json')['passed'] and len(lf)==64 and len(pf)==8
docs=ROOT/'docs'
def write(name,text): (docs/name).write_text(text.strip()+'\n',encoding='utf-8')
def link(r): return f'[{r}](../runs/{r}/manifest.json)'
def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n|'+ '|'.join(['---']*len(headers))+'|\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)

lock=read_json(v3.SEAL)
verification=read_json(sr/'runner-verification.json')
write('V3_RUNNER_VERIFICATION.md',f'''
# Nghiệm thu runner V3

PASS — {link(smoke)}. `scripts/test_v3.py`: bốn nhóm regression qua; `scripts/verify_v3_resume.py`: nghiệm thu hai block/resume qua. Hồ sơ máy đọc: [runner-verification.json](../runs/{smoke}/runner-verification.json), [integrity-audit.json](../runs/{smoke}/integrity-audit.json), [interrupt-audit.json](../runs/{smoke}/interrupt-audit.json).

Kiểm thử SIGINT thực trong một đơn vị smoke nhỏ ở scratch: process benchmark con được dừng, attempt interrupted giữ nguyên; lần thử kế tiếp chạy đủ 10 rep mới, chỉ một attempt được chấp nhận, không ghép rep. Không sửa hoặc thêm rep vào run nghiệm thu.

Fresh build từ snapshot bằng GCC 15.2.0, flags đã khóa; không thay thuật toán. TN01: {read_json(sr/'tests/legacy.json')['summary']}; {read_json(sr/'tests/extended.json')['summary']}. Binary/source/libgomp/environment được ghi và xác minh.

Khóa toàn bộ 1.438 logical / 1.086 nguồn / 352 alias theo khóa thực thi V3; năm phạm vi 869/202/15/1.071/1.086. Hai lịch độc lập, 11 nguồn smoke, {len(sf)} đơn vị measure/block, {len(sf)*10} rep và {len(sf)*2} warm-up. Dừng có chủ đích sau toàn bộ block 1; bảng thiếu block 2 không có pooled/Gap. Resume chỉ đo 11 đơn vị thiếu; toàn bộ file attempt block 1 giữ nguyên SHA-256. Resume lần hai không sinh attempt mới. Không ghép rep giữa attempt.

Tính trực tiếp median 20 rep cho mọi nguồn smoke khớp pooled export. Regression dùng phân phối mà median 20 rep khác trung bình hai median để bắt sai công thức; quartile inclusive/IQR, SD mẫu/CV, signed drift/Gap, cờ Gap25/CV20 đều được kiểm tra. Gap cao vẫn giữ 20 rep. Alias chỉ xuất logical_statistics/coverage, raw chỉ có nguồn độc lập. Kiểm tra sửa CSV, source, binary, provenance và raw bị từ chối trong scratch, không sửa run gốc. Gate schema 1/V1/V2 bị từ chối; SHA V1 vẫn {v3.locked.SHA256}.

SHA CSV V3: `{lock['matrix_sha256']}`. SHA protocol: `{lock['protocol_sha256']}`. Seal ở [v3-lock.json](../protocol/v3-lock.json).

Run smoke phát triển trước đó giữ nguyên để truy vết; không dùng trong nghiệm thu hay pooled V3. Không chạy preflight mục tiêu 32/32 V1/V2.
''')

lt=v3.tables(lr,lm,lf)
rows=[]
for p in lt['pairs']:
    ss={b:next(s for s in lt['statistics'] if s['measure_id']==p['measure_id'] and s['block_id']==b) for b in (1,2,'pooled')}
    rows.append([p['algo'],p['n'],p['threads'],f"{ss[1]['median_s']*1000:.3f}",f"{ss[2]['median_s']*1000:.3f}",f"{p['gap']:.1%}",f"{ss[1]['cv']:.1%}",f"{ss[2]['cv']:.1%}"])
elapsed=sum(r['process_elapsed_s'] for r in lf.values())
maxrss=max(r['data']['usage']['peak_rss_kib'] for r in lf.values())
minram=min(r['memory_before']['available'] for r in lf.values())/2**30
write('V3_LARGE_WORKLOAD_REPORT.md',f'''
# Xác nhận workload lớn V3

PASS kỹ thuật — {link(large)}. Đúng một nhóm đã khóa, seed lịch 2026121011/2026121012: Copy/Blocked/Blocked-opt/Blelloch × n=2^23,2^26 × p=4,12,14,16. 32 nguồn độc lập, 64 đơn vị được chấp nhận, 640 rep, 128 warm-up. Không chạy lại để cải thiện Gap/CV.

Tất cả process exit 0, đúng đầu ra/team; đầy đủ rep, hash/provenance, không timeout, không major fault timed, không thay đổi swap counters. RAM khả dụng trước cấp phát thấp nhất {minram:.3f} GiB; peak RSS process lớn nhất {maxrss/2**20:.3f} GiB. Tổng elapsed 64 process thực tế {elapsed:.3f} giây; đây chưa bao gồm TN01/build/sampler startup. Nguồn chi tiết: [attempts](../runs/{large}/attempts), [coverage](../runs/{large}/summary/coverage.json), [thống kê](../runs/{large}/summary/statistics.csv), [raw](../runs/{large}/summary/raw.csv).

{sum(p['gap_over_25'] for p in lt['pairs'])}/32 cặp có Gap>25%; giữ toàn bộ dữ liệu. Gap/CV là chỉ báo diễn giải, không là gate 32/32. Hai block cùng host không chứng minh độ ổn định nhiều ngày/máy. Không suy từ nhóm này rằng đủ RAM/timing cho n=2^27 hoặc Par3.

{table(['Kernel','n','p','M1 ms','M2 ms','Gap','CV1','CV2'],rows)}

![Hai median và IQR; vạch đỏ là Gap cao](../runs/{large}/summary/uncertainty.png)

Không dùng một pooled median để xếp hạng khi Gap cao. Áp dụng toàn bộ quy tắc so sánh bảo thủ trong UNCERTAINTY_ANALYSIS_PLAN.md. Nhiệt độ/xung/migration và ánh xạ P/E host chưa đủ bằng chứng; telemetry chỉ mô tả đồng thời.
''')

pt=v3.tables(pr,pm,pf)
ps={(s['measure_id'],s['block_id']):s for s in pt['statistics']}
observations=[]; passed=[]
for p in (4,16):
    a=next(k for k,c in pm['measures'].items() if c['threads']==p and c['algo']=='v5')
    z=next(k for k,c in pm['measures'].items() if c['threads']==p and c['kind']=='profile')
    hs=[ps[z,b]['median_s']/ps[a,b]['median_s']-1 for b in (1,2)]
    gaps=[next(x['gap'] for x in pt['pairs'] if x['measure_id']==k) for k in (a,z)]
    cvs=[ps[k,b]['cv'] for k in (a,z) for b in (1,2)]
    ok=max(gaps)<=.25 and max(cvs)<=.2 and min(hs)>=0 and abs(hs[0]-hs[1])<=.10
    passed.append(ok)
    for b in (1,2):
        observations.append([p,b,f"{ps[a,b]['median_s']*1e6:.3f}",f"{ps[z,b]['median_s']*1e6:.3f}",f'{hs[b-1]:.2%}',f"{ps[a,b]['cv']:.2%}",f"{ps[z,b]['cv']:.2%}"])
    observations.append([p,'gate',f'Gap V5 {gaps[0]:.2%}',f'Gap inst {gaps[1]:.2%}',f'ΔH {abs(hs[0]-hs[1]):.2%}','PASS local' if ok else 'chưa phân giải',''])
write_json(pr/'profiling-decision.json',dict(local_p4=passed[0],local_p16=passed[1],tn06_all_15_accepted=False,
           scope='n=2^20,B=32768,p=4/16 only',quantitative_phase_conclusions=False))
write('V3_PROFILING_OVERHEAD.md',f'''
# Hiệu chỉnh overhead TN06

{link(profile)}. V5/instrumented tại n=2^20, B=32768, p=4/16; block 1 A–B, block 2 B–A trong từng p, 10 rep và hai warm-up/lượt. Tổng 8 process, 80 rep, 16 warm-up. Đầu ra/team/RAM/paging/toàn vẹn đều qua guard kỹ thuật.

{table(['p','Block','V5 median µs','Instrumented median µs','H','CV V5','CV inst'],observations)}

Gate cục bộ p=4: {'PASS' if passed[0] else 'CHƯA PHÂN GIẢI'}; p=16: {'PASS' if passed[1] else 'CHƯA PHÂN GIẢI'}. Điều kiện đã phê duyệt: hai Gap≤25%, CV từng block≤20%, H1/H2 không âm và |H1−H2|≤10 điểm phần trăm. Kết quả chỉ có giá trị tại các tọa độ đã đo. **TN06 toàn bộ 15 cấu hình chưa nghiệm thu; không chặn 1.071 nguồn combined.** Không đo lại để tìm overhead thuận lợi.

Không kết luận định lượng tỷ lệ thời gian các pha, không trừ overhead trung bình khỏi kernel/pha. Wall-time chính nằm trong [statistics](../runs/{profile}/summary/statistics.csv); phase logs theo thread nằm riêng trong `attempts/*/*/*/result.json`. Các phase dùng omp_get_wtime trên từng thread, là thời gian tường theo thread, không phải CPU time; tổng phase thread không bằng wall-time kernel. Ghép chỉ số rep giữa hai process chỉ là mô tả, không là cặp đồng thời. Chưa có phép đo riêng chi phí mỗi lời gọi timer; H là overhead tổng instrumentation quan sát được.
''')

# Scenario estimate includes setup/validation by extrapolating process elapsed, not just timed reps.
grid={}
for (mid,b),r in lf.items():
    c=lm['measures'][mid]
    grid.setdefault((c['algo'],c['n'],c['threads']),[]).append(r['process_elapsed_s'])
grid={k:mean(v) for k,v in grid.items()}
def estimate(c):
    algo=c.algo
    family=algo if algo in ('copy','blocked','blocked_opt','blelloch') else 'blocked_opt'
    p=min((4,12,14,16),key=lambda p:abs(p-c.threads))
    n=2**23 if c.n<=2**23 else 2**26
    base=grid[family,n,p]
    scale=max(.01,c.n/n)
    if algo=='blelloch': scale*=math.log2(max(2,c.n))/math.log2(n)
    factor=1
    if algo in ('seq','omp_scan'): factor=2
    if algo=='hillis_steele': factor=4*math.log2(max(2,c.n))/23
    if c.kind=='compact': factor=3
    if c.kind=='profile': factor=2
    if c.tn=='TN07': factor=max(1,32768/c.block)
    return max(.01,base*scale*factor)
erows=[]
matrix=v3.check_matrix(docs/v3.CSV)
for scope in v3.SCOPES[:5]:
    items=v3.selection(scope,matrix)
    t=2*sum(estimate(c) for mid,c in items)
    ram=max(c.array_bytes for mid,c in items)/2**30
    erows.append([scope,len(items),len(items)*20,len(items)*4,f'{t/60:.1f}',f'{t*.5/60:.1f}–{t*3/60:.1f}',f'{ram:.3f} + 0.750'])
write('V3_RESOURCE_ESTIMATE.md',f'''
# Dự toán tài nguyên V3

Số đo thực: nhóm lớn 32 tọa độ, 64 process, tổng elapsed {elapsed:.3f}s, RSS lớn nhất {maxrss/2**20:.3f} GiB, RAM khả dụng trước đo thấp nhất {minram:.3f} GiB. Đây là số đo mới PASSIVE/spread, hai block; không dùng ETA Full cũ. TN01 fresh smoke mất {sum(read_json(sr/'tests'/f'{s}.json')['elapsed_s'] for s in ('legacy','extended')):.1f}s, cộng build và startup. Đóng ứng dụng có thể thay tải nền, không bảo đảm giảm thời gian/biến động.

**Bảng dưới hoàn toàn là ngoại suy kịch bản, không là số đo Full hoặc khoảng tin cậy.** Điểm dự toán lấy mean elapsed process hai block theo kernel/n/p từ nhóm lớn; ánh xạ p gần nhất trong 4/12/14/16, tuyến tính n (Blelloch thêm log n), sàn process 10ms. Kernel chưa đo dùng Blocked-opt làm proxy: Seq/omp_scan ×2, Hillis ×4·log2(n)/23, compact ×3, instrumented ×2, ablation ×1. TN07 thêm max(1,32768/B) để dự phòng số tile/barrier. Phân bổ này có tính giả định mạnh, đặc biệt p=1/2, B nhỏ, compaction, Hillis và n=2^27. Khoảng 0,5–3 lần chỉ là phân tích nhạy cảm, không bảo đảm thời gian nằm trong đó; có thể vượt đáng kể. Không gọi các proxy là số đo.

{table(['Scope','Nguồn','Rep','Warm-up','Điểm phút','Kịch bản phút','Array GiB + reserve'],erows)}

Cộng TN01/build/sampler vào các dự toán trên; timeout mỗi process 1.200s là guard lỗi, không là ETA. Chỉ 32 tọa độ đại diện trực tiếp trong 1.086 nguồn (2,95%); nhóm lớn chưa kiểm chứng mọi thuật toán/tier. Tách các Run ID này khỏi benchmark chính thức; không dùng làm baseline speedup chính thức. Required tối đa array 2 GiB +768MiB; extension tối đa 3 GiB +768MiB. Guard RAM/cgroup kiểm tra lại trước từng cấp phát, n=2^27 và Par3 vẫn có thể bị hoãn. Telemetry/WIndows/WSL dùng thêm RAM ngoài ước lượng array.
''')

write('V3_GO_NO_GO.md',f'''
# Quyết định V3

**GO có điều kiện cho thu thập required (869), extension-no-tn06 (202), hoặc combined (1.071), theo cùng môi trường đã khóa và guard từng cấu hình.** Runner nghiệm thu; workload lớn 64/64 đơn vị kỹ thuật hợp lệ. Gap/CV cao được giữ và báo, không làm NO-GO kỹ thuật V3. Không xác nhận cả chiến dịch đã đo hay mọi cấu hình đủ RAM.

**TN06 15 nguồn và all 1.086: chưa nghiệm thu, gate chặn.** Calibration chỉ bao phủ n=2^20,p=4/16, không đủ suy rộng toàn lưới. Tiếp tục các TN khác bằng combined. Kết quả overhead cục bộ: p4={passed[0]}, p16={passed[1]}.

Bằng chứng: {link(smoke)}, {link(large)}, {link(profile)}. Runner entry point mới kiểm tra schema/seal V3 và bằng chứng large cùng source/môi trường; không sử dụng gate V1/V2. Toàn bộ NO-GO cũ giữ nguyên. Các run phát triển không được đưa vào số đo chính thức. Không thay thuật toán/chương 1–4, không xóa run cũ, không commit/push; chưa chạy Full V3.
''')
write('V3_EXECUTION_GUIDE.md',f'''
# Chạy V3 trực tiếp từ terminal WSL

Có thể đóng Chrome, VS Code và Codex, giữ terminal WSL. Giữ nguồn/build toolchain, AC/power plan, CPU/cgroup như bằng chứng; runner kiểm tra lại và từ chối nếu khác. Không cần mở IDE hay dịch vụ Codex. Lệnh dưới là chiến dịch chính thức **combined 1.071 nguồn**, hai lịch toàn cục seed 2026121001/2026121002, khóa phạm vi trước block 1; không gồm TN06 chưa nghiệm thu.

```bash
cd /mnt/c/Users/Cuongdz/parallel-computing/CuoiKi/experiments_v2
bash scripts/v3_terminal.sh run combined --execute --gate-run {large}
```

Muốn chỉ required, thay `combined` bằng `required` (869); chỉ extension không TN06 dùng `extension-no-tn06` (202). Mỗi lệnh tạo Run ID riêng, in ngay đầu. Extension chạy sau required không bổ sung cùng Run ID, không có hai lịch toàn cục như combined/all và không lấy baseline Run ID khác. All/TN06 hiện bị chặn có chủ đích; không đổi gate để ép chạy.

```bash
# Thay RUN_ID bằng Run ID mới do lệnh chính thức in ra
bash scripts/v3_terminal.sh status RUN_ID
bash scripts/v3_terminal.sh resume RUN_ID
bash scripts/v3_terminal.sh verify RUN_ID
```

Ctrl+C dừng, giữ stdout/stderr và mọi attempt. Resume dùng cùng lịch/phạm vi, bỏ qua block đã chấp nhận, đo lại toàn bộ đơn vị bị ngắt; không ghép rep. Retry tối đa một lần cho interruption/timeout/paging/hạ tầng sau xử lý nguyên nhân; lỗi correctness/team/source phải điều tra và tạo Run ID mới khi đổi mã/môi trường. Không resume chỉ để giảm Gap/CV. Nếu RAM hoãn, xem missing reasons và giải phóng ứng dụng phù hợp rồi resume. Block 2 chỉ bắt đầu khi toàn bộ block 1 được chấp nhận.

`verify` xác minh tính hợp lệ của dữ liệu hiện có, kể cả run chưa đủ. Chỉ gọi hoàn tất khi status có đủ 2×nguồn và `summary/coverage.json` có `independent_complete` bằng số nguồn; xem `summary/missing.csv` và coverage logical để biết baseline/alias ngoài scope. Baseline thiếu để trống, không nhập dữ liệu run khác.

Kết quả: `runs/RUN_ID/attempts` giữ mọi lần thử; `summary/raw.csv` chỉ rep độc lập; `statistics.csv` per-block/pooled; `logical_statistics.csv` có alias; `pairs.csv` có Gap/drift; `coverage.csv`, `coverage.json`, `missing.csv`; `uncertainty.png` thể hiện median/IQR và Gap cao. `sessions` có telemetry host/guest và sampler overhead. Mỗi lần resume tạo telemetry session riêng.

Kiểm tra bằng chứng bàn giao (chỉ đọc):

```bash
bash scripts/v3_terminal.sh verify {large}
bash scripts/v3_terminal.sh verify {profile}
python3 scripts/test_v3.py
```

Không chạy script verification resume trên run chính thức. Không đổi CSV/protocol/seal sau niêm phong. SHA CSV `{lock['matrix_sha256']}`; protocol `{lock['protocol_sha256']}`. Không tự động khởi chạy Full V3 trong phiên bàn giao này.

## Bộ hồ sơ

- [Giao thức chính thức](EXPERIMENT_PROTOCOL_V3.md)
- [CSV V3](FINAL_EXPERIMENT_MATRIX_V3.csv)
- [Nghiệm thu runner](V3_RUNNER_VERIFICATION.md)
- [Workload lớn](V3_LARGE_WORKLOAD_REPORT.md)
- [Overhead TN06](V3_PROFILING_OVERHEAD.md)
- [Dự toán tài nguyên](V3_RESOURCE_ESTIMATE.md)
- [Quyết định GO/NO-GO](V3_GO_NO_GO.md)
- Hướng dẫn thực thi này là tệp thứ tám; [SHA-256 bộ bàn giao](V3_SHA256SUMS.txt), [receipt kiểm tra](V3_DELIVERY_CHECK.json).
''')
print('Delivered seven Markdown documents and V3 CSV; no campaign started by delivery script.')
