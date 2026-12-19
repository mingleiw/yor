# Eval protocol: do agents write more correct code in yor?

Written 2026-12-19, before any run. Changes after a run are logged at the
bottom with the reason, never silently.

## Question

Given the same natural-language spec, the same model and the same budget, does
an agent writing yor ship code that passes an independent hidden test suite
more often, and claim "done" on wrong code less often, than an agent writing
Python, TypeScript or Rust?

## Arms

| Arm | Language and tools the agent gets |
|---|---|
| python | Python 3.13, may write and run its own tests (pytest available) |
| typescript | TypeScript strict (`tsc --strict`), node 22, may write and run its own tests |
| rust | Rust stable (`cargo`/`rustc`), may write and run its own tests (`cargo test`) |
| yor | yor at the commit under test, its agent skill (skills/yor/SKILL.md) and all `python3 -m yorc` commands |

Same model for every arm (the subagent model of this session). Same prompt
template; only the language section differs. Same budget: each agent gets a
batch of tasks and the instruction to spend about the same care on each; no
arm gets extra tries. Agents never see the hidden tests or the reference
implementations.

## Tasks

- Small-to-medium functions over integers, booleans and integer arrays (what
  every arm, yor included, can express today). Categories: search, sort and
  selection, counting, prefix/window arithmetic, overflow-prone arithmetic,
  parsing digit/character arrays, state machines, invariants over arrays,
  interval and index math.
- Every task has: a spec in plain English with every edge case stated (empty
  input, ties, bounds, value ranges), a signature per language, a reference
  implementation written by the eval author in Python, and an input generator.
- Value ranges are stated. Integers fit in signed 64-bit; where the spec says
  the result fits in signed 64-bit it does, but intermediates may not
  (overflow is a deliberate trap for fixed-width arms). TypeScript uses
  `bigint` for integers so precision is not an artificial handicap; Rust uses
  `i64` in signatures and may use wider types inside.
- Two task sets, both written before round 1: **dev** (round 1 and fixing)
  and **held-out** (only used to score after fixes; never shown to anyone
  fixing yor). A SHA-256 of the held-out file is recorded below before round 1.
  Each later round that needs fresh tasks gets a newly written held-out set,
  hashed before the round's fixes are known.

## Hidden tests

Generated from the reference implementation, independently of any solution:
hand-written edge cases (empty, single element, all equal, extremes of the
value range, sorted/reverse-sorted, duplicates, boundaries of every stated
condition) plus 300 seeded random inputs per task, biased toward small sizes
and toward extreme values. Expected outputs come from the reference. The
reference itself is cross-checked by a second, brute-force implementation on
the random inputs where one exists.

A solution passes a task only if it returns the expected value on every
hidden input, without crashing, within a time limit (Python/TS/Rust: 10 s for
the whole suite; yor via its interpreter with contracts checked: 120 s, since
it is a tree-walking interpreter). A yor contract violation at run time is a
failure (the code broke its own promise).

## Measures (per arm)

1. **Hidden pass rate**: tasks passed / tasks attempted (primary).
2. **Silent wrong answers**: the agent's final report says the task is done
   and correct, yet hidden tests fail. Agents must end each task with
   `STATUS: DONE` or `STATUS: UNSURE <why>`.
3. **Bugs caught by tooling before done**: from the agent's own log, count
   bugs its tools (tests, type checker, compiler, verifier) found that it then
   fixed. Self-reported; treated as indicative only.
4. **Cost**: wall time and tool calls per task where the harness reports them.
5. **Not expressible**: tasks the arm could not write in its language.

## Runs and statistics

Each (task, arm) is run by at least 2 independent agents per round (more when
the budget allows). All arms run at the same time, one subagent per
(arm, batch). Report pass rate with a Wilson 95% interval and a paired
comparison per task (yor vs each baseline: tasks where only one passes),
with an exact sign test. "yor leads" means its held-out pass rate is higher
and the paired sign test gives p < 0.05, or, if every arm is near ceiling,
that it has fewer silent wrong answers with the same test. Small n is stated
in every report.

## Fix loop

After a round: for every task where yor fails or ties a failing baseline, read
the transcript and classify the cause (spec misread, language gap, verifier
gap, tooling/error message, skill text, agent gave up). Fix yor or hand the
issue to the features/agent threads. Then score on held-out tasks only. Stop
when yor leads every baseline on held-out sets by the rule above, or when three
rounds in a row bring no real gain (raised from two at D's ask, before any run); report which.

## Honesty rules

- Never drop a task, a run or a column after seeing results. If a task is
  found broken (reference wrong, spec ambiguous), it is fixed or dropped for
  every arm, and the change is logged below.
- Report every number, including those where yor loses.
- Raw runs (solutions, agent reports, test logs) are kept under
  notes/runs/<round>/.

## Log of changes

(none yet)
- 2026-12-19 09:40 UTC, before round 1: dev set sha256 4c9aa6a28c2f758d3ea7160ac2179673e0a541ab1ea014fe206d4716b364c91e,
  held-out set 1 sha256 8e8cf74978ba7e961030f5316741917c4065d4bcb0527a161396b29c0e0c5c95 (two generator
  fixes in h07/h16 made before any run, so that generated inputs meet their own stated ranges).
- Round 1 layout: 24 dev tasks in 4 batches of 6; 2 independent agents per (arm, batch); prompt template in
  notes/agent-prompt.md. Agents work on local disk; yor arm uses a frozen copy of the repo.
- Round 1 result (dev set, 1 agent per arm per batch, 16 agents): every arm passed 24/24 tasks on the
  hidden tests, 0 silent wrong answers anywhere. The set is at ceiling for this model, so it cannot
  separate the arms. The planned second agent per batch was not run (it could only add more ties).
  Held-out set 1 is of the same difficulty, so it cannot decide anything either; it stays sealed and
  will still be run and reported. Decision: write a harder benchmark (medium-size tasks with many
  interacting rules), dev and held-out halves, designed before any agent sees them.
  Agent wall time per batch of 6: Python/TS/Rust 25-40 s; yor 1.4-11 min.
  yor agents reported: contracts can't state sums or counts (pure fns can't recurse), so 7 of 24
  contracts were partial; cvc5 "unknown" blocked `done` on 2 tasks Z3 proved.
- 2026-12-19 ~10:45 UTC, before round 2: hard sets written and sealed. harddev sha256
  54020e07621fe58ea6e0f32a8e0430db98a347acccee6077b782a01170c2806d (16 tasks x01-x16),
  hardheld sha256 e1b0b7f152a21a1076b5f9de27537dbd3c1a6a70c099fcd2e11f9002805372a8 (16 tasks y01-y16).
  References cross-checked where an independent oracle exists (Python's UTF-8/UTF-16 codecs, base64/base32
  re-encoding, datetime, ipaddress, eval for expressions, brute force for small inputs). Generators were
  rebalanced so valid and invalid inputs are both well represented.
- Round 2 layout: harddev, 4 batches of 4 tasks, 2 agents per (arm, batch) = 32 agents at once, same
  prompt as round 1; yor arm still uses the round-1 frozen repo (main 7687cb3) as the baseline.
- Round 2 result (harddev, 2 agents per arm per batch, 32 agents): every arm passed 32/32 (task-runs) on the
  hidden tests, 0 silent wrong answers. Every agent, in every language, wrote an independent reference
  (brute force, a standard library decoder, datetime, ...) and fuzzed against it; no agent's code had a
  bug its tests caught, except yor-specific annotation/claim problems. yor agents mostly chose
  `tested fn` on these tasks (contracts too weak to prove), so their evidence was the same differential
  testing as the other arms. Wall time per batch of 4: Python ~45-110 s, TS ~50-120 s, Rust ~60-400 s,
  yor ~160-480 s.
- Fixes between round 2 and 3 (driven by what yor agents hit, not by any loss): if-expressions; recursive
  pure fns as executable specs (contracts can say `result == ref(...)`); effect words usable as names; heap
  cap instead of crashing property tests; 5M default fuel; bounds-aware test inputs; cvc5 "unknown" after
  a Z3 proof no longer blocks done. Merged the features thread (records, typed arrays, strings, for loops).
  yor under test in round 3: swarm/eval d95715a (frozen copy).
- Very hard sets written before any agent saw them (drafted by a helper, reviewed by a second helper for
  ambiguity; two spec sentences clarified before sealing, matching the references): vhdev sha256
  63366b0f69cb5aa1fecc2fc141f0b302cd294ee0a7035e99588de01f27600b06 (v01-v08), vhheld sha256
  12a371c20c447f17173c52304fbb1e14a7b5a87012ecdd5ac484e657a0ee2ee8 (w01-w08).
- Round 3 layout: vhdev + hardheld + vhheld = 32 tasks, 8 batches of 4, 2 agents per (arm, batch) = 64 agents.
  Held-out results (hardheld, vhheld) are the scored ones; vhdev is dev.
- Round 3 wave 1 found a harness error, not an agent error: 16 hidden inputs in hardheld (y03 6, y08 7, y10 2,
  y13 1) were outside the ranges their specs state (e.g. hi = 10^18 + 3 where the spec says hi <= 10^18). yor
  agents had copied the stated ranges into `requires`, so their run-time contract checks rejected those inputs
  (counted as 2 failures); the other arms just returned an answer. Fix, applied to every arm: per-task input
  validators (validators.py) written from each spec's "Values" line; the generator now skips inputs outside them.
  All hardheld scores, every arm, are recomputed on the corrected tests. harddev had no such inputs.
- Round 3 result (64 agents): every arm passed all 64 task-runs (vhdev 16, hardheld 32, vhheld 16), 0 silent
  wrong answers. Totals over rounds 1-3: 120/120 task-runs per arm; held-out 48/48 per arm. Median minutes per
  task (first agent file to report): Python 0.12, TypeScript 0.14, Rust 0.13, yor 0.75.
- Stop decision: three rounds in a row with no gain for yor relative to the baselines (all arms at ceiling).
  yor does not lead any baseline on held-out tasks, so per the agreement there is no push and no "best" claim.
  Everything is committed locally on swarm/eval.
- Round 4 (decided after the stop rule, at the coordinator's call under D's "loop until best"; a new condition,
  reported separately from rounds 1-3): larger programs under a tight, equal budget.
  Tasks: progdev p01-p06 (sha256 b4c702354f195df991e44f4ad62182983b65282bacd4a3c23c6dafe8a316faa6) and held-out
  progheld q01-q06 (sha256 88e73a5d706bac6168032b8dbf9d2c9c331ab41a09faababcb254c11c3714519): assembler+VM,
  spreadsheet, SQL subset, elevator, packet receiver, Lisp; mini language, make, KV store with transactions, CPU
  scheduler, heap allocator, JSON query. 40-78 line specs, 60-265 line references, each cross-checked by a second
  implementation; a reviewer found one hidden-test-relevant ambiguity (p03 error priority), clarified before sealing.
  Budget: at most 14 tool calls per batch of 2 tasks, every call counted, same text for every language (the prompt
  is otherwise unchanged). Layout: 6 batches x 4 arms x 2 agents = 48 agents at once. Tool calls actually used are
  recorded from the harness and reported. yor under test: swarm/eval baa10b7 (features maps/sets + agent loop merged).
- 217 tests pass at baa10b7.
- Round 4 result (48 agents; 16 had to be relaunched after the session limit of 32 concurrent agents, same
  prompt, nothing else changed): every arm passed all 24 task-runs (progdev 12, progheld 12; about 320-355 hidden
  tests per task), 0 silent wrong answers. No agent exceeded the 14-call budget. Mean tool calls per batch:
  progdev Py 6.3, TS 7.0, Rust 6.0, yor 9.5; progheld Py 6.0, TS 6.0, Rust 6.5, yor 9.8 (max 12, yor).
  Median wall minutes per task (agent duration / 2): progdev Py 1.48, TS 1.69, Rust 1.76, yor 3.79; progheld
  Py 1.32, TS 1.37, Rust 1.42, yor 2.91. Self-reported bugs caught by own tools: yor 5 (interpreter frame limit,
  fuel limit x3, no-shadowing rule), TS 1 (JS call stack), Py 0, Rust 0. All 24 yor files used draft `fn` with
  no proofs and one contract line in total: under the tight budget yor agents did not use verification.
- Round 4 is a fourth flat round. yor does not lead any baseline on held-out tasks. No push; everything stays
  committed locally on swarm/eval.
