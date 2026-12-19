# Agent practice tasks

Twelve small specs used to find where coding agents stall in yor. A pilot agent gets
only `skills/yor/SKILL.md`, one spec and a `yor` command that logs each call
(`yor_logged.py`: set `YOR_ROOT` to the repository and `PILOT_LOG` to a log file). It
must reach `DONE` within 25 runs without weakening the spec.

Measured Dec 19, 2026 (one agent per task, same prompt both times):

| | before (7687cb3) | after (swarm/agent) |
|---|---|---|
| tasks reaching DONE with the spec as written | 10 / 12 | 10 / 12 (+ gcd with `--z3-only`) |
| runs to the first DONE, over those 10 tasks | 32 | 10 |
| tasks needing any fix after the first run | 4 of 12 | 2 of 12 |
| runs spent, all 12 tasks | 66 | 38 |

count_eq can't be stated (contracts have no fold yet), in both. gcd's last
two steps (quantified facts over `%` by a variable) are proved by Z3 but not
by cvc5.

## Round 2: harder tasks, speed and proof success (Dec 19, 2026)

Ten harder specs (`h*.md`: folds, Kadane, two pointers, fast power, a two-function
ledger). Baseline is the merged branch before this round (69d4b74); after is 11f8d9b
plus the search budget.

- Pilot agents, baseline: all 10 reached DONE, 9 in one `next`; max_subarray took 6 runs
  and over an hour (each run 9 to 18 minutes, mostly undecided mutant checks).
  After: max_subarray DONE in 3 runs; its slow first run (an `exists` invariant the
  solver can't witness) now answers in 44 s instead of about 18 minutes, with advice
  to keep a ghost witness.
- Time to verdict (`speed.py`: every final pilot solution, 22 files, one cold `next`
  each, run one after another): 1596 s -> 310 s in total, median 5.0 s -> 2.3 s.
  max_subarray 1079 s -> 90 s, longest_run 182 s -> 4 s; gcd now reaches DONE.
- Invariants recovered (`synth.py`: remove one non-trivial loop invariant from a
  final solution, ask for a checked fix): 6 of 41 -> 29 of 41.
