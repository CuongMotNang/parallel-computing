from stability import *
from contextlib import contextmanager
@contextmanager
def sampling(root):
    stop = Event()
    durations, usage = [], []

    def guest_sample():
        start = thread_time()
        with (root / "guest-load.jsonl").open("x", encoding="utf-8", buffering=1) as log:
            while True:
                t0 = perf_counter_ns()
                cpu = Path("/proc/stat").read_text().splitlines()[0].split()[1:]
                load = Path("/proc/loadavg").read_text().strip()
                log.write(json.dumps({"utc": stamp(), "cpu_jiffies": list(map(int, cpu)),
                                      "loadavg": load}) + "\n")
                durations.append((perf_counter_ns() - t0) / 1000)
                if stop.wait(.5):
                    break
        usage.append(thread_time() - start)

    process = None
    with (root / "windows-sampler.log").open("xb") as log:
        try:
            script = command(["wslpath", "-w", str(ROOT / "scripts" / "sample_windows_v3.ps1")]).stdout.strip()
            output = command(["wslpath", "-w", str(root)]).stdout.strip()
            process = subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive",
                                        "-ExecutionPolicy", "Bypass", "-File", script, output],
                                       stdin=subprocess.DEVNULL, stdout=log, stderr=log)
            deadline = monotonic() + 12
            while not (root / "windows-load.csv").exists() and process.poll() is None and monotonic() < deadline:
                sleep(.1)
        except (OSError, subprocess.SubprocessError) as exc:
            log.write(f"{exc}\n".encode())
        guest = Thread(target=guest_sample)
        guest.start()
        try:
            sleep(.8)
            yield
        finally:
            sleep(.8)
            stop.set()
            guest.join()
            (root / "telemetry-stop").touch()
            if process is not None:
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=5)
            write_json(root / "telemetry-overhead.json", {
                "guest_count": len(durations), "guest_sampler_thread_cpu_s": usage[0] if usage else None,
                "guest_wall_us_median": median(durations) if durations else None,
                "guest_wall_us_max": max(durations) if durations else None,
                "windows_exit": process.returncode if process is not None else None,
                "method": "sampler CPU and per-read wall cost; no paired kernel-on/off test",
            })


