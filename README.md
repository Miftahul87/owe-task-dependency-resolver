# dependency-resolver-speed

A prototype task for [OpenWorldEngineer](https://github.com/Mercor-Intelligence/OpenWorldEngineer) (OWE-Bench), proposed for version 2. It follows the same Harbor task layout as the published tasks.

**Status: ready for review.** The task builds and runs end to end under Harbor 0.23.0 with local Docker: the `oracle` agent scores 1.0 and the `nop` agent scores 0.0. The reference solves every hidden instance inside the limit, so a full score is shown to be reachable.

## The task

The agent gets a correct but slow package dependency resolver (plain chronological backtracking) and must make it solve as many hidden package graphs as possible, each within a CPU-time budget.

- **Type:** scaffolded. A working codebase is improved toward a measurable target.
- **Category:** Software / Algorithms.
- **Why it is open-world:** strong solutions come from published work the brief does not hand over, such as constraint propagation, PubGrub, conflict-driven clause learning and the resolvers in pip, uv and Cargo.

## Scoring

- 64 hidden instances across eight sizes, from 45 packages with 8 versions each to 125 packages with 14 versions each.
- An instance counts only if the solution passes an exact constraint check. No model judges anything.
- Raw score is the fraction solved. The reward rescales it so the supplied baseline is 0 and solving everything is 1, which gives partial credit for partial progress.

| Resolver | Solved | Reward | Slowest solved instance |
|---|---|---|---|
| Baseline (`environment/workspace/resolver.py`) | 9 / 64 | 0.00 | 7.5 s |
| Reference (`solution/resolver.py`, propagation + smallest-domain-first) | 64 / 64 | 1.00 | 4.96 s |

Measured with the verifier image (Python 3.13) under Docker, limit 10 CPU seconds per instance.

## Timing

The budget is **CPU time, not wall-clock time**, so other load on the grading machine does not change the result.

- Each instance gets 10 CPU seconds on the reference machine, counted over the resolver process, its threads and any child process it waits for. Anything still running when the resolver exits is killed.
- The verifier first times a fixed pure-Python workload and scales the limit by it, so a slower grading machine allows proportionally more time. On the reference machine the calibration takes 0.244 s (stable to about 1% across runs).
- A wall-clock backstop of three times the limit stops a resolver that sleeps instead of computing.

## How the sizes were chosen

The first version used sizes up to 200 packages with 20 versions. Encoding each instance as SAT and timing it with CaDiCaL, a state-of-the-art C solver, showed why that could not work:

| Packages | CaDiCaL time per instance |
|---|---|
| up to 100 | under 0.1 s |
| 120 | 0.2 to 0.4 s |
| 140 | 0.4 to 4.4 s |
| 160 | 0.4 to 15.7 s |
| 200 | 7 to 36 s |

Pure Python is one to two orders of magnitude slower than C, so the top three sizes were out of reach for any standard-library resolver, and a full score was impossible. The sizes now stop at 125 packages, where the reference still needs up to 5 s, half the limit. A pure-Python CDCL resolver was also tried as a reference; on these graphs it was slower than propagation with smallest-domain-first branching, which is why the latter is the shipped reference.

## Layout

```
tasks/dependency-resolver-speed/
  instruction.md            prompt given to the agent
  task.toml                 metadata, limits, scoring anchors
  environment/              agent image: baseline resolver, generator, local evaluator
  tests/                    verifier image: hidden-seed suite and exact checker
  solution/                 reference resolver
```

## Run it

With Harbor and Docker:

```
harbor run -p tasks/dependency-resolver-speed -a oracle   # reference, reward 1.0
harbor run -p tasks/dependency-resolver-speed -a nop      # baseline, reward 0.0
```

Without Docker:

```
cd tasks/dependency-resolver-speed
python3 tests/verify.py environment/workspace/resolver.py   # baseline
python3 tests/verify.py solution/resolver.py                # reference
```

## Anti-gaming

- Every instance is built around a planted solution, so anyone who learns the hidden seed can regenerate the answers. The verifier therefore runs submitted code as an unprivileged user in its own session and makes `/tests` unreadable to it.
- Hidden instances use a different seed from the public development suite.
- The checker validates every package, version and requirement, so empty, partial or invented answers fail.

## Open work

1. **Agent runs.** Only the `oracle` and `nop` agents have been run. Runs with frontier coding agents are needed to see where they land between the baseline and the reference.
2. **Realism.** Instances are synthetic. Graphs derived from real package indexes would bring the task closer to real resolver workloads.

## License

Apache-2.0.
