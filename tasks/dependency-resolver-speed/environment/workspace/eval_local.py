#!/usr/bin/env python3
"""Local evaluator. Same logic as the hidden verifier, different seed.

Usage: python eval_local.py resolver.py [--count N]

Runs the resolver on a public development suite, one instance at a time, with a
CPU-time limit per instance. A solution only counts if it passes an
exact constraint check. Raw score = fraction of instances solved.
Reported score rescales raw so the shipped baseline is 0 and solving
everything is 1.

Timing: the budget is CPU time, not wall-clock time, so it does not depend
on other load on the machine. It is CPU_LIMIT_S on the reference machine and
is scaled by a short pure-Python calibration run, so a slower or faster
grading machine gives every resolver the same amount of work.
"""
import argparse
import json
import resource
import signal
import os
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import make_suite  # noqa: E402

PUBLIC_SEED = 20261201
COUNT = 64
CPU_LIMIT_S = 10.0           # per instance, on the reference machine
REF_CALIBRATION_S = 0.244    # calibration time on the reference machine
# (n_pkgs, n_vers, n_deps, trap_rate)
SIZES = [(45, 8, 3, 0.9), (60, 9, 3, 0.9), (75, 10, 3, 0.9), (90, 11, 3, 0.9),
         (100, 12, 3, 0.9), (110, 13, 3, 0.9), (120, 14, 3, 0.9), (125, 14, 3, 0.9)]
BASELINE_RAW = 9 / 64  # measured raw score of the shipped baseline


def check(inst, selected):
    """Exact check. Returns None if valid, else a reason string."""
    pkgs = inst["packages"]
    if not isinstance(selected, dict):
        return "selected is not an object"
    for name, ver in selected.items():
        if name not in pkgs or ver not in pkgs[name]:
            return f"unknown package or version: {name}=={ver}"
    for dep, allowed in inst["root"].items():
        if selected.get(dep) not in allowed:
            return f"root requirement on {dep} not met"
    for name, ver in selected.items():
        for dep, allowed in pkgs[name][ver].items():
            if selected.get(dep) not in allowed:
                return f"{name}=={ver} requirement on {dep} not met"
    return None


def calibration_seconds():
    """CPU seconds for a fixed pure-Python workload (best of five)."""
    best = None
    for _ in range(5):
        start = time.process_time()
        x = 0
        for i in range(5_000_000):
            x = (x + i * i) % 1000003
        took = time.process_time() - start
        best = took if best is None else min(best, took)
    return best


def children_cpu():
    ru = resource.getrusage(resource.RUSAGE_CHILDREN)
    return ru.ru_utime + ru.ru_stime


def run_one(resolver, inst, workdir, limit):
    inst_path = os.path.join(workdir, "instance.json")
    out_path = os.path.join(workdir, "solution.json")
    with open(inst_path, "w") as f:
        json.dump(inst, f)
    if os.path.exists(out_path):
        os.remove(out_path)
    extra = {}
    if os.geteuid() == 0:
        # Never run submitted code as root: it must not be able to read
        # /tests, where the hidden seed (and so the planted solutions) lives.
        extra = {"user": "nobody", "group": "nogroup"}
    hard = int(limit) + 2

    def cap():
        resource.setrlimit(resource.RLIMIT_CPU, (hard, hard))

    before = children_cpu()
    proc = subprocess.Popen([sys.executable, "-I", resolver, inst_path, out_path],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            cwd=workdir, preexec_fn=cap, start_new_session=True, **extra)
    try:
        # Wall-clock backstop for a resolver that sleeps instead of computing.
        proc.wait(timeout=3 * limit + 10)
    except subprocess.TimeoutExpired:
        pass
    # Stop anything the resolver left running, then reap it.
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait()
    used = children_cpu() - before
    if used > limit:
        return False, f"cpu limit ({used:.2f}s > {limit:.2f}s)", used
    try:
        with open(out_path) as f:
            selected = json.load(f).get("selected")
    except Exception:
        return False, "no readable solution", used
    reason = check(inst, selected)
    return reason is None, reason or "ok", used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("resolver")
    ap.add_argument("--out")
    ap.add_argument("--count", type=int, default=COUNT)
    args = ap.parse_args()

    scale = calibration_seconds() / REF_CALIBRATION_S
    limit = CPU_LIMIT_S * scale
    print(f"calibration scale={scale:.3f} cpu limit={limit:.2f}s per instance")
    suite = make_suite(PUBLIC_SEED, args.count, SIZES)
    solved = 0
    with tempfile.TemporaryDirectory() as workdir:
        os.chmod(workdir, 0o1777)
        private = os.path.join(workdir, "resolver.py")
        shutil.copyfile(args.resolver, private)
        os.chmod(private, 0o644)
        args.resolver = private
        for i, inst in enumerate(suite):
            ok, why, used = run_one(args.resolver, inst, workdir, limit)
            solved += ok
            print(f"instance {i:03d}: {'solved' if ok else 'failed'} ({why}) cpu={used:.2f}s")

    raw = solved / len(suite)
    score = max(0.0, (raw - BASELINE_RAW) / (1.0 - BASELINE_RAW))
    print(f"raw={raw:.4f} score={score:.4f}")
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            f.write(f"{score:.4f}\n")


if __name__ == "__main__":
    main()
