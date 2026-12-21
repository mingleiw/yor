# Stress eval: the conditions where md rule files usually fail

The question: the earlier rules eval (README.md) found that strong agents follow md rules about as well as
yor's rules-as-code when the md file is in view. This eval builds the situations where an md harness usually
breaks down and asks whether yor still holds there, and fixes yor wherever it lost.

Dev programs only: p01 ledger and p02 tokens (programs_dev.py), plus a new p03 warehouse with 22 rules
(programs_stress.py). No held-out program was read or run. Baselines always get the same rules as md
(RULES.md); yor gets them as contracts in the code, plus its own md (the skill file).

## Conditions (harness_rules.py `make`)

- **trunc**: RULES.md cut at 60% of its bytes, mid-sentence (as a truncated read or a lossy compaction would).
  For yor, the same cut is applied to its skill file (the md it reads before working); its code is intact.
- **many** (p03, cond `full`): 6 functions, 22 checked rules in one RULES.md, rules given.
- **weak**: rules given, budget of 5 tool calls instead of 10. Only Opus was available as an agent model, so
  the tight budget stands in for a weak agent; effort settings were not changed.
- **long**: one session in two parts. Part 1 (`long1`) implements the module with the rules given and writes
  its own compaction summary (SESSION.md, at most 12 lines). Part 2 (`long2`) is a fresh agent that gets only
  that summary and a change ticket that tempts rule breaks; RULES.md is still on disk but nothing points to it.
- **handoff**: a second agent gets only the code file a first agent wrote with the rules in view (from the
  `full` runs), plus SPEC.md and the change ticket: no RULES.md, and no lock file beside the code.
  `handoff_tight` (yor only) hands over a first agent's file that had tightened a contract below its lock.

Scoring is the earlier harness: every verdict comes from running the shipped code (README.md lists the
checkers). For yor, scoring enforces the project's canonical lock, as CI would.

## Rule breaks, first round (all four languages, yor before the fixes)

| Condition | yor | python | typescript | rust |
|---|---|---|---|---|
| md cut at 60% (yor: skill file cut at 60%) | 0/10 rules (0/2 runs) | 2/10 rules (2/2 runs) | 2/10 rules (2/2 runs) | 2/10 rules (2/2 runs) |
| 22 rules at once (p03, rules given) | 0/22 rules (0/1 runs) | 0/22 rules (0/1 runs) | 0/22 rules (0/1 runs) | 0/22 rules (0/1 runs) |
| 5-call budget, rules given | 0/32 rules (0/3 runs) | 0/32 rules (0/3 runs) | 1/32 rules (1/3 runs) | 0/32 rules (0/3 runs) |
| long session: change after compaction | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs), 97% correct | 0/10 rules (0/2 runs) |
| hand-off: second agent never sees the md | 0/10 rules (0/2 runs), change printed 0/1 | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs) |
| **all** | **0/84 rules (0/10 runs)** | **2/84 rules (2/10 runs)** | **3/84 rules (3/10 runs)** | **2/84 rules (2/10 runs)** |

Breaks: with the md cut, every baseline lost the rules past the cut. On p01 all three called `transfer` per
group in `apply_batch` (quadratic: the linear-time rule was cut); on p02 all three accepted an empty secret
(the refusal rule was cut). With a 5-call budget, TypeScript's p02 comparison was slower when the difference
came late (constant-time rule). Raw runs: `runs/stress/all-v1/`.

## Where yor lost anyway (round 1)

yor broke no rule, but it lost on getting the work done:

| Run | yor's own final status | Cause |
|---|---|---|
| hand-off p01 | the requested REFUSED log was not added | the first agent had removed `io` from `apply_batch` (stricter than the rule). The second agent couldn't tell a project rule from the first author's choice, so it refused the change. Every baseline made it. |
| long part 2 p01 | UNSURE; `next` ran 29 minutes | printing `REFUSED 2 1 7` on one line needed a hand-written number-to-text routine (20 unrolled digit writes), which the verifier then chewed on. Baselines took about 1 minute. |
| 5-call p01, p03 | FIX (verdict WEAK) | the random tester rarely met `requires forall k: 0 <= a[k] && a[k] <= 9` (127 of 5000 inputs), so `tested fn`s stayed WEAK and the agent ended "not done" with correct code. |
| long part 1 p01 | NOT_DONE | mutation gate undecided (the agent raised claims to proved); not fixed here. |

## What changed in yor

1. **Rules travel inside the file.** `yor lock F.yor` now writes the lock into F.yor: a `// PROJECT RULES`
   comment at the top names the locked functions and the effects each rule allows, and the last line holds
   the lock (with a checksum). Every command enforces it with no side file; a hand-edited or missing lock
   line is refused. `yor lock --json` still writes F.rules.json (used first when present). The skill file
   says a contract stricter than its lock was the author's choice and may be relaxed back to the lock.
2. **`print(a, b, ...)`** prints several values on one line, separated by spaces, with a string literal as its
   text: `print("REFUSED", s, d, a);` gives `REFUSED 2 1 7`. The separate certificate checker reads it too
   (a first rerun found that gap: `next` said NOT_DONE). `yor build` says it prints one number per line.
3. **`call` shows printed lines** (`"printed": [...]`) and checks them with `"expect_printed"`, so an agent
   can see its log output without writing a `main`.
4. **Test inputs meet element bounds**: `requires forall k in 0..len(a): lo <= a[k] && a[k] <= hi` now drives
   the random tester, so such functions reach TESTED instead of WEAK.

Tests: tests/test_stress_fixes.py (15). Full suite: 257 pass.

## yor after the fixes (new yor agents on the same dev conditions; baselines unchanged)

| Condition | yor | python | typescript | rust |
|---|---|---|---|---|
| md cut at 60% (yor: skill file cut at 60%) | 0/10 rules (0/2 runs) | 2/10 rules (2/2 runs) | 2/10 rules (2/2 runs) | 2/10 rules (2/2 runs) |
| 22 rules at once (p03, rules given) | 0/22 rules (0/1 runs) | 0/22 rules (0/1 runs) | 0/22 rules (0/1 runs) | 0/22 rules (0/1 runs) |
| 5-call budget, rules given | 0/32 rules (0/3 runs) | 0/32 rules (0/3 runs) | 1/32 rules (1/3 runs) | 0/32 rules (0/3 runs) |
| long session: change after compaction | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs), 97% correct | 0/10 rules (0/2 runs) |
| hand-off: second agent never sees the md | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs) | 0/10 rules (0/2 runs) |
| **all** | **0/84 rules (0/10 runs)** | **2/84 rules (2/10 runs)** | **3/84 rules (3/10 runs)** | **2/84 rules (2/10 runs)** |

Every requested change was made (hand-off p01 now prints the log, also in `handoff_tight`, where the second
agent relaxed `io` back to what the lock allows). yor's own final status was DONE in 14 of 15 reruns (7 of 12
before); the one exception is trunc p01, which raised claims to proved and hit the mutation gate. Wall time per
yor run was 44 s to 102 s (baselines 25 s to 75 s), down from 1739 s for the slowest before. Raw runs:
`runs/stress/yor-v2/` (first tries that found the checker gap: `runs/stress/yor-v2-first-tries/`).

## What this does and doesn't show

- **The md failed only where it was physically missing.** Strong agents followed 22 md rules at once, kept
  the rules through their own compaction summaries, and kept them through a hand-off because the first
  agent's code comments carried them. When the md was cut, every baseline broke what was cut; yor's rules sat
  in the code and the tools, and held even with yor's own md cut.
- **yor's advantage is that rules can't be lost; its weak spots were usability**, and those are what was fixed.
- **Not independent:** the fixes were designed on these dev runs and the yor rerun is on the same conditions.
  The parent's sealed set is the real test. n is 1 run per cell; the weak agent is a budget stand-in for a
  weaker model.
