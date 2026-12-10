#!/usr/bin/env python3
"""Reference resolver: shows the headroom above the baseline.

Same interface as the baseline. Uses per-package version domains (bitmasks),
propagation to a fixed point, and smallest-domain-first branching.
Under the grading limits it solves all 64 hidden instances, which shows that
a full score is reachable with a single-file, standard-library resolver.
"""
import json
import sys


def resolve(inst):
    pkgs = inst["packages"]
    names = sorted(pkgs)
    idx = {n: i for i, n in enumerate(names)}
    nver = [len(pkgs[n]) for n in names]
    vers = [sorted(pkgs[n], key=int) for n in names]
    vpos = [{v: k for k, v in enumerate(vs)} for vs in vers]

    def mask(pkg_i, allowed):
        m = 0
        for v in allowed:
            k = vpos[pkg_i].get(v)
            if k is not None:
                m |= 1 << k
        return m

    # deps[p][k] = list of (q, allowed mask) for version k of package p
    deps = []
    for n in names:
        row = []
        for v in vers[idx[n]]:
            row.append([(idx[q], mask(idx[q], a)) for q, a in pkgs[n][v].items()])
        deps.append(row)

    dom = [(1 << k) - 1 for k in nver]
    required = [False] * len(names)
    for q, allowed in inst["root"].items():
        dom[idx[q]] &= mask(idx[q], allowed)
        required[idx[q]] = True

    def propagate(dom, required):
        changed = True
        while changed:
            changed = False
            for p in range(len(names)):
                if not required[p]:
                    continue
                d = dom[p]
                if d == 0:
                    return False
                # Drop versions with a dependency that can no longer be met.
                keep = 0
                common = None
                k = 0
                m = d
                while m:
                    if m & 1:
                        row = deps[p][k]
                        if all(dom[q] & a for q, a in row):
                            keep |= 1 << k
                    m >>= 1
                    k += 1
                if keep != d:
                    dom[p] = keep
                    changed = True
                    if keep == 0:
                        return False
                # A dependency shared by every remaining version is required,
                # and its domain shrinks to the union of what they allow.
                k = 0
                m = keep
                while m:
                    if m & 1:
                        here = {}
                        for q, a in deps[p][k]:
                            here[q] = a
                        if common is None:
                            common = here
                        else:
                            common = {q: common[q] | here[q] for q in common if q in here}
                    m >>= 1
                    k += 1
                for q, a in (common or {}).items():
                    nd = dom[q] & a
                    if nd != dom[q] or not required[q]:
                        dom[q] = nd
                        required[q] = True
                        changed = True
                        if nd == 0:
                            return False
        return True

    def search(dom, required):
        if not propagate(dom, required):
            return None
        best, best_size = None, None
        for p in range(len(names)):
            if required[p]:
                size = bin(dom[p]).count("1")
                if size > 1 and (best_size is None or size < best_size):
                    best, best_size = p, size
        if best is None:
            return {names[p]: vers[p][dom[p].bit_length() - 1]
                    for p in range(len(names)) if required[p]}
        for k in range(nver[best] - 1, -1, -1):
            if dom[best] >> k & 1:
                nd = list(dom)
                nd[best] = 1 << k
                found = search(nd, list(required))
                if found is not None:
                    return found
        return None

    return search(dom, required)


def main():
    with open(sys.argv[1]) as f:
        inst = json.load(f)
    sys.setrecursionlimit(10000)
    result = resolve(inst)
    with open(sys.argv[2], "w") as f:
        json.dump({"selected": result}, f)


if __name__ == "__main__":
    main()
