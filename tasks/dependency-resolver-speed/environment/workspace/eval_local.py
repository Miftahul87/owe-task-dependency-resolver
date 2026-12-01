#!/usr/bin/env python3
"""Local evaluator. Same logic as the hidden verifier, different seed.

Usage: python eval_local.py resolver.py [--count N]

Runs the resolver on a public development suite, one instance at a time, with a
wall-clock limit per instance. A solution only counts if it passes an
exact constraint check. Raw score = fraction of instances solved.
Reported score rescales raw so the shipped baseline is 0 and solving
everything is 1.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen import make_suite  # noqa: E402

PUBLIC_SEED = 20261201
COUNT = 64
TIME_LIMIT_S = 5.0
# (n_pkgs, n_vers, n_deps, trap_rate)
SIZES = [(45, 8, 3, 0.9), (60, 8, 3, 0.9), (80, 10, 3, 0.9), (100, 12, 3, 0.9),
         (120, 14, 3, 0.9), (140, 16, 3, 0.9), (160, 18, 3, 0.9), (200, 20, 3, 0.9)]
BASELINE_RAW = 7 / 64  # measured raw score of the shipped baseline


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


def run_one(resolver, inst, workdir):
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
    try:
        subprocess.run([sys.executable, "-I", resolver, inst_path, out_path],
                       timeout=TIME_LIMIT_S, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, cwd=workdir, **extra)
    except subprocess.TimeoutExpired:
        return False, "timeout"
    try:
        with open(out_path) as f:
            selected = json.load(f).get("selected")
    except Exception:
        return False, "no readable solution"
    reason = check(inst, selected)
    return reason is None, reason or "ok"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("resolver")
    ap.add_argument("--out")
    ap.add_argument("--count", type=int, default=COUNT)
    args = ap.parse_args()

    suite = make_suite(PUBLIC_SEED, args.count, SIZES)
    solved = 0
    with tempfile.TemporaryDirectory() as workdir:
        os.chmod(workdir, 0o777)
        private = os.path.join(workdir, "resolver.py")
        shutil.copyfile(args.resolver, private)
        os.chmod(private, 0o644)
        args.resolver = private
        for i, inst in enumerate(suite):
            ok, why = run_one(args.resolver, inst, workdir)
            solved += ok
            print(f"instance {i:03d}: {'solved' if ok else 'failed'} ({why})")

    raw = solved / len(suite)
    score = max(0.0, (raw - BASELINE_RAW) / (1.0 - BASELINE_RAW))
    print(f"raw={raw:.4f} score={score:.4f}")
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            f.write(f"{score:.4f}\n")


if __name__ == "__main__":
    main()
