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
