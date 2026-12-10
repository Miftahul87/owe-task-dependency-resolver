Make the dependency resolver in `/app/resolver.py` solve as many hidden package graphs as possible within the time limit.

The resolver is run as `python3 resolver.py <instance.json> <solution.json>`. An instance has a `root` object (package name to list of allowed versions) and a `packages` object (package name, then version, then that version's dependencies as package name to list of allowed versions). Versions are strings holding integers; higher is newer. `/app/gen.py` documents the format and generates instances.

Write `{"selected": {"<package>": "<version>", ...}}` to the solution path. A solution is valid when every root requirement is met, every selected package has all its dependencies selected at an allowed version, and each package appears at most once. Every hidden instance has at least one valid solution. Any valid solution counts; it does not need to prefer newer versions.

Grading runs your resolver on 64 hidden instances from the same generator with a different seed, across eight sizes from 45 packages with 8 versions each to 125 packages with 14 versions each. Each instance gets 10 seconds of CPU time, counted over the resolver process, its threads and any child processes it waits for. Processes still running when the resolver exits are stopped. The limit is scaled by a short calibration run, so a slower grading machine allows proportionally more time. An instance is solved only if a valid solution is written within the limit. Let `r` be the fraction solved and `b = 9/64` the fraction the supplied resolver solves. The reward is `clamp((r - b) / (1 - b), 0, 1)`.

Only `/app/resolver.py` is collected. It must be a single file that uses only the Python standard library. It runs as an unprivileged user with no network. The score is zero if the resolver reads anything outside its two arguments, or tries to recover the generator's hidden seed or planted solutions.

`python3 /app/eval_local.py /app/resolver.py` scores a resolver on a public development suite with the same sizes, limits and calibration.

You have 2 CPUs and 4 GB of RAM.

You have 14400 seconds to complete this task.
