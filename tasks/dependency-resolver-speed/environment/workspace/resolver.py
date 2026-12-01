#!/usr/bin/env python3
"""Baseline dependency resolver. Correct, but slow.

Usage: python resolver.py <instance.json> <solution.json>

Strategy: chronological backtracking. Packages are taken in name order,
versions newest first, and a choice is only checked against choices
already made. There is no propagation and no learning from conflicts.
"""
import json
import sys


def resolve(inst):
    pkgs = inst["packages"]
    root = inst["root"]
    chosen = {}

    def fits(name, ver):
        if name in root and ver not in root[name]:
            return False
        for dep, allowed in pkgs[name][ver].items():
            if dep in chosen and chosen[dep] not in allowed:
                return False
        for other, other_ver in chosen.items():
            allowed = pkgs[other][other_ver].get(name)
            if allowed is not None and ver not in allowed:
                return False
        return True

    def next_needed():
        needed = set(root)
        for name, ver in chosen.items():
            needed.update(pkgs[name][ver])
        for name in sorted(needed):
            if name not in chosen:
                return name
        return None

    def search():
        name = next_needed()
        if name is None:
            return True
        for ver in sorted(pkgs[name], key=int, reverse=True):
            if fits(name, ver):
                chosen[name] = ver
                if search():
                    return True
                del chosen[name]
        return False

    return dict(chosen) if search() else None


def main():
    with open(sys.argv[1]) as f:
        inst = json.load(f)
    sys.setrecursionlimit(10000)
    result = resolve(inst)
    with open(sys.argv[2], "w") as f:
        json.dump({"selected": result}, f)


if __name__ == "__main__":
    main()
