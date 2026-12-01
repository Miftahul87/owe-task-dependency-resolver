# dependency-resolver-speed

A prototype task for [OpenWorldEngineer](https://github.com/Mercor-Intelligence/OpenWorldEngineer) (OWE-Bench), proposed for version 2. It follows the same Harbor task layout as the published tasks.

**Status: prototype.** The task logic and verifier run and are measured below. The Docker images have not been built or run under Harbor yet, and the ceiling has not been validated (see "Open work").

## The task

The agent gets a correct but slow package dependency resolver (plain chronological backtracking) and must make it solve as many hidden package graphs as possible, each within 5 seconds.

- **Type:** scaffolded. A working codebase is improved toward a measurable target.
- **Category:** Software / Algorithms.
- **Why it is open-world:** strong solutions come from published work the brief does not hand over, such as PubGrub, conflict-driven clause learning and the resolvers in pip, uv and Cargo.

## Scoring

- 64 hidden instances across eight sizes, from 45 packages with 8 versions each to 200 packages with 20 versions each.
- An instance counts only if the solution passes an exact constraint check. No model judges anything.
- Raw score is the fraction solved. The reward rescales it so the supplied baseline is 0 and solving everything is 1, which gives partial credit for partial progress.

| Resolver | Solved | Reward |
|---|---|---|
| Baseline (`environment/workspace/resolver.py`) | 7 / 64 | 0.00 |
| Reference (`solution/resolver.py`, propagation + smallest-domain-first) | 41 / 64 | 0.60 |

Measured with Python 3.13 on a shared cloud machine. The reference clears the five smaller sizes almost entirely, solves 2 of 8 at 140 packages, and none at 160 or 200, so there is real headroom above it.

## Layout

```
tasks/dependency-resolver-speed/
  instruction.md            prompt given to the agent
  task.toml                 metadata, limits, scoring anchors
  environment/              agent image: baseline resolver, generator, local evaluator
  tests/                    verifier image: hidden-seed suite and exact checker
  solution/                 reference resolver
```

## Run it locally

```
cd tasks/dependency-resolver-speed
python3 tests/verify.py environment/workspace/resolver.py   # baseline
python3 tests/verify.py solution/resolver.py                # reference
```

## Anti-gaming

- Every instance is built around a planted solution, so anyone who learns the hidden seed can regenerate the answers. The verifier therefore runs submitted code as an unprivileged user and makes `/tests` unreadable to it.
- Hidden instances use a different seed from the public development suite.
- The checker validates every package, version and requirement, so empty, partial or invented answers fail.

## Open work

1. **Ceiling.** It is not yet shown that all 64 instances can be solved in 5 seconds in pure Python. The largest sizes need a stronger reference (conflict learning) or resizing.
2. **Timing noise.** Wall-clock limits vary between machines. A deterministic budget, such as a counted number of constraint checks, would make scores reproducible.
3. **Realism.** Instances are synthetic. Adding graphs derived from real package indexes would bring the task closer to real resolver workloads.
4. **Harbor run.** Build both images and run the task end to end under Harbor.

## License

Apache-2.0.
