"""Executable experiment matrix. Invoke through scripts/run.py."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json

SCAN = ("seq", "hillis_steele", "blelloch", "blocked", "blocked_opt", "omp_scan")
P6 = (1, 2, 4, 8, 12, 16)
P9 = (1, 2, 4, 6, 8, 10, 12, 14, 16)
RETENTION = (0, 10, 25, 50, 75, 100)
ABLATION = ("v0", "v1", "v2", "v3", "v4", "v5", "no_tiling", "no_padding",
            "no_simd_pragma", "no_private_offsets", "no_double_buffer")
DEFAULT_BLOCK = 1 << 15
TARGET_CPU = "i5-12500H"
GIB = 1 << 30


@dataclass(frozen=True)
class Config:
    tn: str
    kind: str
    algo: str
    n: int
    threads: int
    block: int = DEFAULT_BLOCK
    per_thread: int = 0
    bind: str = "false"
    places: str = "threads"
    retention: int = -1

    @property
    def id(self):
        digest = sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()
        return f"{self.tn}-{digest[:20]}"

    @property
    def timing_scope(self):
        if self.kind == "profile":
            return "instrumented"
        if self.algo == "omp_scan":
            return "kernel_with_compiler_scratch_allocation"
        return "kernel"

    @property
    def array_bytes(self):
        base = 16 * self.n
        if self.algo in ("hillis_steele", "omp_scan"):
            return base + 8 * self.n
        if self.algo == "blelloch":
            return base + 8 * (1 << (self.n - 1).bit_length())
        if self.kind == "compact" and self.algo == "par3":
            return base + 16 * self.n
        return base


def scan_grid(tn, sizes, threads, algorithms):
    for n in sizes:
        for algo in algorithms:
            for p in (1,) if algo == "seq" else threads:
                yield Config(tn, "scan", algo, n, p)


def full():
    yield from scan_grid("TN02", (1 << k for k in range(16, 28)), P6, (*SCAN, "copy"))
    yield from scan_grid("TN03", (1 << k for k in (16, 18, 20, 23, 26)), P9, SCAN)
    for per_thread in (1 << 16, 1 << 20):
        for p in (1, 2, 4, 8, 16):
            for algo in (*SCAN[1:], "copy"):
                yield Config("TN04", "scan", algo, p * per_thread, p, per_thread=per_thread)
    for n in (1 << 20, 1 << 23, 1 << 26):
        for p in (4, 8, 16):
            for algo in ABLATION:
                yield Config("TN05", "ablation", algo, n, p)
            yield Config("TN05", "scan", "blocked_opt", n, p)
    for n in (1 << 20, 1 << 23, 1 << 26):
        for p in (2, 4, 8, 12, 16):
            yield Config("TN06", "profile", "blocked_opt_profile", n, p)
            for k in range(9, 21):
                yield Config("TN07", "scan", "blocked_opt", n, p, block=1 << k)
    yield from scan_grid("TN08", (1 << k for k in (16, 20, 23, 26, 27)),
                         P6, ("seq", "blocked", "blocked_opt", "copy"))
    for n in (1 << 20, 1 << 26):
        for p in P6:
            for algo in ("blocked", "blocked_opt"):
                for bind in ("false", "close", "spread"):
                    yield Config("TN09", "scan", algo, n, p, bind=bind)
    for n in (1 << 20, 1 << 23, 1 << 26):
        for ratio in RETENTION:
            yield Config("TN10", "compact", "seq", n, 1, retention=ratio)
            for p in P6:
                for algo in ("par3", "fused"):
                    yield Config("TN10", "compact", algo, n, p, retention=ratio)


def pilot():
    for row in full():
        if row.n > (1 << 20) or row.threads not in (1, 4, 16):
            continue
        if row.tn in ("TN02", "TN03", "TN08") and row.n not in (1 << 16, 1 << 20):
            continue
        if row.tn == "TN07" and row.block not in (512, DEFAULT_BLOCK, 1 << 20):
            continue
        yield row


def smoke():
    n = 4099
    yield from scan_grid("TN02", (n,), (1, 4), (*SCAN, "copy"))
    yield from scan_grid("TN03", (n,), (1, 6), ("seq", "blocked_opt"))
    for p in (1, 4):
        yield Config("TN04", "scan", "blocked_opt", 1024 * p, p, per_thread=1024)
    for algo in ABLATION:
        yield Config("TN05", "ablation", algo, n, 4, block=128)
    yield Config("TN05", "scan", "blocked_opt", n, 4, block=128)
    yield Config("TN06", "profile", "blocked_opt_profile", n, 4, block=128)
    for block in (512, DEFAULT_BLOCK):
        yield Config("TN07", "scan", "blocked_opt", n, 4, block=block)
    yield from scan_grid("TN08", (n,), (4,), ("seq", "blocked_opt", "copy"))
    for bind in ("false", "close", "spread"):
        yield Config("TN09", "scan", "blocked_opt", n, 4, bind=bind)
    for ratio in RETENTION:
        for algo in ("seq", "par3", "fused"):
            yield Config("TN10", "compact", algo, n, 1 if algo == "seq" else 4, retention=ratio)


MODES = {"smoke": smoke, "pilot": pilot, "full": full}
