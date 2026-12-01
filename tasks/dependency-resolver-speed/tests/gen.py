"""Instance generator for the dependency-resolver task.

Every instance is satisfiable: a solution is planted first and all
constraints are built around it. Non-planted versions are mostly "traps"
that look fine locally but conflict deeper in the graph.

Instance format (JSON):
{
  "root":     {"<pkg>": ["<allowed version>", ...], ...},
  "packages": {"<pkg>": {"<version>": {"<dep pkg>": ["<allowed version>", ...]}}}
}
Versions are strings holding integers; a higher integer is a newer version.
"""
import random


def make_instance(seed, n_pkgs, n_vers, n_deps, trap_rate):
    rng = random.Random(seed)
    names = [f"pkg{i:03d}" for i in range(n_pkgs)]
    versions = [str(v) for v in range(1, n_vers + 1)]
    planted = {p: rng.choice(versions) for p in names}

    def allowed_set(dep, must_include, must_exclude):
        size = rng.randint(1, max(1, n_vers // 2))
        pool = [v for v in versions if v != planted[dep]]
        picked = set(rng.sample(pool, min(size, len(pool))))
        if must_include or (not must_exclude and rng.random() < 0.5):
            picked.add(planted[dep])
        return sorted(picked, key=int)

    packages = {}
    for p in names:
        packages[p] = {}
        others = [q for q in names if q != p]
        for v in versions:
            deps = rng.sample(others, min(n_deps, len(others)))
            is_planted = v == planted[p]
            trap = (not is_planted) and rng.random() < trap_rate
            entry = {}
            for i, q in enumerate(deps):
                # A trap version excludes the planted version of one dependency.
                exclude = trap and i == len(deps) - 1
                entry[q] = allowed_set(q, is_planted, exclude)
            packages[p][v] = entry

    root_pkgs = rng.sample(names, min(3, n_pkgs))
    root = {q: allowed_set(q, True, False) for q in root_pkgs}
    return {"root": root, "packages": packages}


def make_suite(seed, count, sizes):
    """sizes: list of (n_pkgs, n_vers, n_deps, trap_rate) cycled over."""
    rng = random.Random(seed)
    suite = []
    for i in range(count):
        n_pkgs, n_vers, n_deps, trap_rate = sizes[i % len(sizes)]
        suite.append(make_instance(rng.getrandbits(48), n_pkgs, n_vers, n_deps, trap_rate))
    return suite
