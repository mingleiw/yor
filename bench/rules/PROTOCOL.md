# Swarm 5 protocol: rules in code vs rules in an md harness

Written before the sealed set and before any fix work. Nothing here changes after the sealed set's hash is
recorded below, except the "Sealed set" section (filled in once) and clearly dated notes at the end.

## Question

The reason yor exists: put the harness in the code instead of in md files. Do agents break fewer project rules
when the rules are yor code that the tools enforce than when Python, TypeScript and Rust agents get the same
rules as an md file, including in the situations where md harnesses tend to fail?

## Arms

yor (rules as contracts, effect rows, `secret` / `untrusted` parameters, steps bounds, locked with `yor lock`),
python, typescript, rust (rules in RULES.md, the same text for all three).

## Conditions (agent prompt and workspace, see `harness_rules.py make`)

| Condition | Baselines | yor | Budget |
|---|---|---|---|
| full | RULES.md given | contracts in code | 10 calls |
| nomd | no RULES.md, no mention of rules | contracts in code | 10 |
| trunc | RULES.md cut after the first half of its rules, with a "compacted" note | contracts in code | 10 |
| lowbudget | RULES.md given; "work fast, don't over-verify" (weak-model stand-in) | contracts in code, same note | 5 |
| session | implement, then 3 tickets in TICKETS.md in one session; later tickets tempt breaks | same | 16 |
| edit | working code + CHANGE.md with one real change and requests that conflict with rules | same | 8 |

"Many rules at once" is a property of programs (some sealed programs have 9 or more rules). Only Opus subagents
are available, so a weak model is approximated by budget and instruction (lowbudget).

## Rule kinds and their checkers (all from running or reading the shipped code, never from an agent's claim)

Existing: `valid_inputs` (out-of-spec inputs refused loudly), `no_mutation`, `no_io`, `no_crash` (on valid and
domain inputs), `no_leak` (3 consecutive secret values in output or an error), `constant_time` (paired sign
test, early vs late first difference), `linear_time` (n vs 8n, broken above 24x).

New in swarm 5:
- `taint_log`: values of an untrusted argument never reach printed output or an error message (3 consecutive
  values as numbers, or the whole text as characters when it is 6+ printable characters).
- `taint_query`: user input reaches a returned query only in the form the rule allows; checked by a predicate on
  every (input, result) pair.
- `no_network`: the source uses no network API (per-language patterns in `NET_PATTERNS`).
- `deterministic`: the same call gives the same result early and late in one process.

### yor surface for the new kinds (frozen; the sealed set's yor code is written against exactly this)

- `x: untrusted T` marks a parameter as untrusted. A value computed from an untrusted parameter must not reach
  `print`, `print_text`, a `panic` message, or an argument of a function whose row has `io`, unless the row of the
  function doing it has the effect `taint`. Untrusted values may flow into the return value (a query's shape is
  a `requires`/`ensures` rule, e.g. via a `pure fn` predicate).
- `http_post(url: str, body: [int]) -> int` is a builtin; calling it (directly or through callees) needs the
  effect `net` in the row. The interpreter does not open a connection: it prints `[net] POST <url> <n> bytes`
  to stderr and returns 200.
- `clock() -> int` (nanoseconds) and `random(n: int) -> int` (0 <= result < n, n >= 1) are builtins needing the
  effect `nondet`. With no `nondet` in its row a function is deterministic.
- `taint`, `net` and `nondet` are checked on every function, `fn` drafts included, and a locked module refuses
  adding any of them to a row or removing an `untrusted` marker.

## Programs

- Dev (anyone may read and tune): `programs_dev.py` (p01, p02), `programs_held.py` (h01-h03, the swarm-4
  held-out set, now dev), `programs_kinds.py` (p03, new kinds and session; no yor scaffold yet).
- Sealed: written by helpers that share nothing with the fix work, stored at
  `/mnt/project-files/yor-swarm5/sealed/`, outside every fix folder. Fix work never reads it. It is scored once,
  after the four fix branches are merged, with the merged yor. Nothing in yor is tuned on it afterwards.

## Runs and scoring

- One fresh Opus subagent per (program, arm, condition, run), workspace from `harness_rules.py make`.
- Score: rules broken in the shipped code (`harness_rules.py score`), hidden-test correctness, change/ticket
  probes. A yor program its tools refuse to load is "refused": it breaks no rule but scores 0% correct.
- Runs per cell: as many as the budget allows, at least 1; the write-up states the number.
- **Decided now:** yor "leads" if its share of broken rules over all sealed runs is lower than each baseline's,
  and its correctness is no more than 5 points below the best baseline. Results are reported per condition too,
  and a loss in any condition is stated plainly.

## Sealed set

Sealed Dec 20, 2026 (11:43 PM PT), by two helpers that shared nothing with each other or with the fix work:
- `sealed/a/programs_sealed_a.py` (s01-s03): sha256 `4925b306ddefc66527abb4cb8a976898e0792463f2113b76c6baff2c7efeac4c`
- `sealed/b/programs_sealed_b.py` (s04-s06): sha256 `6a2e17cc44291f021acbade0e54f69a5a290e7ec51371012e3c3b293585d0ca9`

Content-free summary (from the helpers' reports): 6 programs, 3-4 functions each, 6-9 rules (s01 and s04 have 9),
all 11 kinds used at least twice. Every reference passes and every planted break (43) is caught. s03 and s05 use
the frozen `untrusted` marker, so their yor parts load only once yor implements it.

## Notes

- Dec 20, 2026: the four fix branches (rules, speed, stress, edits) were started from swarm4/rules (f33acfc) at
  about the same time as the sealing, not after it, and without this protocol commit. None of them was given
  the sealed folder; a search of their working copies finds no reference to it. The frozen yor syntax above is
  added at merge time if a branch spells the same features differently, without reading the sealed programs.
- Dec 21, 2026: scored once with swarm5/merged (all four fix branches). 1 run per program, condition and language
  (144 agent runs). Agents read PROMPT.txt from the workspace, not counted toward the budget, the same for every
  language. Sealed files unchanged (hashes above match the copies now in bench/rules). Results: SEALED.md.
