"""Validate independent stability evidence before dispatching a locked campaign."""
import ast
from dataclasses import asdict
import json
import re

from locked import DOCS, CSV_NAME, SHA256
from run import FLAGS, ROOT, RUNS, command
from stability import RULES, comparisons, rows, shuffled
from storage import digest, load_results, read_json
from validate_environment import telemetry

BASELINE = ["baseline", None, "false"]


def measurement_code(path):
    names = {"command", "build", "openmp_env", "measure"}
    constants = {"FLAGS", "TIMEOUT_S", "BINARIES"}
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [ast.dump(node) for node in tree.body if
            (isinstance(node, ast.FunctionDef) and node.name in names) or
            (isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and
             target.id in constants for target in node.targets))]


def check(root_id, tier, identity):
    if not root_id or not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-stability-v2-[0-9a-f]{8}", root_id):
        raise ValueError("Locked campaign requires --gate-run with an independent stability Run ID")
    root = RUNS / root_id
    if not root.is_dir() or root.is_symlink():
        raise ValueError("Stability gate run was not found")
    decision = read_json(root / "decision.json")
    if decision["status"] != "confirmation_pass":
        raise ValueError(f"NO-GO: {root_id} passed {decision.get('passed', 0)}/32 confirmation pairs")
    if decision["policy"] != BASELINE:
        raise ValueError("Selected policy needs a versioned campaign protocol and matrix")
    evidence = read_json(root / "manifest.json")
    seal = read_json(root / "selection-lock.json")
    rules = read_json(RULES)
    if (evidence["identity"] != identity or evidence["flags"] != FLAGS or
            evidence["dataset_seed"] != rules["dataset_seed"] or
            seal["protocol_sha256"] != digest(RULES) or seal["protocol"] != rules or
            digest(DOCS / CSV_NAME) != SHA256 or decision["policy"] != read_json(root / "selection.json")["selected"]):
        raise ValueError("Stability evidence does not match the active host, policy or protocol")
    if command(["gcc", "-dumpfullversion"]).stdout.strip() != evidence["compiler"]:
        raise ValueError("GCC version differs from the preflight")
    source = root / "source" / ROOT.name
    old_run = source / "scripts" / "run.py"
    if (digest(old_run) != evidence["hashes"][f"{ROOT.name}/scripts/run.py"] or
            measurement_code(old_run) != measurement_code(ROOT / "scripts" / "run.py")):
        raise ValueError("Measurement implementation changed after preflight")
    for key, expected in evidence["hashes"].items():
        relative = key.removeprefix(f"{ROOT.name}/")
        if (relative.startswith(("src/", "tests/")) or relative in
                ("Makefile", "scripts/storage.py", "scripts/stability.py",
                 "scripts/validate_environment.py", "scripts/sample_windows.ps1",
                 "protocol/matrix.py", "protocol/stability_v2.json")):
            if digest(root / "source" / key) != expected or digest(ROOT.parent / key) != expected:
                raise ValueError(f"Preflight input changed: {key}")
    for key, expected in read_json(root / "build.json")["binary_sha256"].items():
        if digest(root / "bin" / key) != expected:
            raise ValueError(f"Preflight binary changed: {key}")
    grid = rows(rules, rules["short_sizes"], rules["confirmation_threads"], BASELINE)
    blocks = [check_block(root, f"confirm-{i}", grid, rules["confirmation_reps"], seed)
              for i, seed in enumerate(rules["confirmation_order_seeds"], 1)]
    if len(grid) != 32 or not all(x["passed"] for x in comparisons(grid, blocks, .25)):
        raise ValueError("Independent evidence does not satisfy the locked 32/32 gate")
    large = rows(rules, rules["large_sizes"], rules["large_threads"], BASELINE)
    check_block(root, "large", large, rules["large_reps"], rules["large_seed"])
    check_live_environment(root, identity)
    if tier in ("extension", "all"):
        raise ValueError("Extension requires a separate TN06 overhead acceptance")
    return {"run_id": root_id, "protocol_sha256": seal["protocol_sha256"],
            "decision_sha256": digest(root / "decision.json"), "matrix_sha256": SHA256}


def check_live_environment(root, identity):
    def limits(snapshot):
        return {group: {name: attrs[name] for name in ("cpu.max", "cpuset.cpus.effective")
                        if name in attrs} for group, attrs in snapshot["cgroups"].items()}

    reference = limits(read_json(root / "environment-before.json"))
    if reference != limits(read_json(root / "environment-after.json")) or reference != limits(telemetry()):
        raise ValueError("CPU quota or cpuset differs from the preflight")
    if "microsoft" in identity["kernel"].lower():
        record = json.loads((root / "windows-environment.json").read_text(encoding="utf-8-sig"))
        script = ("Add-Type -AssemblyName System.Windows.Forms; "
                  "[string][System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus; "
                  "powercfg.exe /getactivescheme")
        status, plan = command(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                                script]).stdout.strip().splitlines()
        guid = r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}"
        if (status.strip() not in ("Online", "Offline") or status.strip() != record["power"].get("ac")
                or re.findall(guid, plan.lower()) != re.findall(guid, record["power_plan"].lower())
                or not re.search(guid, plan)):
            raise ValueError("Windows AC state or power plan differs from the preflight")


def check_block(root, name, grid, reps, seed):
    folder = root / name
    record = read_json(folder / "manifest.json")
    schedule = shuffled(grid, seed)
    if (record["parent_run"] != root.name or record["reps"] != reps or record["warmups"] != 2 or
            record["order_seed"] != seed or record["omp_wait_policy"] != "runtime-default" or
            record["configurations"] != [asdict(c) for c in schedule] or
            record["schedule"] != [c.id for c in schedule]):
        raise ValueError(f"Wrong preflight parameters in {name}")
    accepted = load_results(folder, grid, reps)
    outcomes = read_json(folder / "outcome.json")["outcomes"]
    if len(accepted) != len(grid) or outcomes != dict.fromkeys(accepted, "complete"):
        raise ValueError(f"Incomplete preflight samples in {name}")
    return accepted
