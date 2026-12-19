# Agents writing yor vs Python, TypeScript and Rust

A head-to-head experiment: the same AI model, the same prompt (only the language block differs), the
same tasks, scored by hidden tests that no agent saw. Protocol written before the first run:
[PROTOCOL.md](PROTOCOL.md) (it also logs every change made after a run, with the reason).
Agent prompt: [agent-prompt.md](agent-prompt.md).

## Results

120 task-runs per language over three rounds (64 different tasks, every task run by 1 or 2 independent
agents per language). "Held-out" tasks were written and sealed before the round that scored them and
were never used to change yor.

| Language | Task-runs | Passed all hidden tests | Silent wrong answers | Marked unsure | Tool findings before done | Median minutes per task |
|---|---|---|---|---|---|---|
| yor | 120 | 120 | 0 | 1 | 19 | 0.75 |
| Python | 120 | 120 | 0 | 1 | 0 | 0.12 |
| TypeScript | 120 | 120 | 0 | 2 | 0 | 0.14 |
| Rust | 120 | 120 | 0 | 1 | 0 | 0.13 |
| *held-out only, each language* | 48 | 48 | 0 | 0-1 | | |

- **Passed all hidden tests:** every one of about 300 inputs per task (hand-picked edge cases plus seeded
  random and extreme inputs), answers from a reference implementation that was cross-checked against an
  independent oracle (standard-library codecs, datetime, ipaddress, brute force).
- **Silent wrong answer:** the agent reported DONE but hidden tests failed. None, in any language.
- **Tool findings:** problems the agent's own tools reported before it finished (self-reported). For yor
  these were mostly language friction (a reused variable name, a reserved word, a missing effect, a claim
  calling a weaker claim, a property test that allocated a huge array); none of the other arms' tools
  found a bug in their code. Per-round numbers: [stats.txt](stats.txt).
- **Minutes per task:** from the first file an agent wrote to its report, divided by tasks in the batch.

With n = 120 per language the 95% interval for every pass rate is about 97-100% (93-100% on the 48
held-out runs), so the languages cannot be told apart on correctness here, and yor costs about five
times as long per task.

### Round 4: larger programs, tight budget

A separate condition, run after the three rounds above: 12 larger programs (an assembler and virtual
machine, a spreadsheet, a SQL subset, an elevator simulation, a packet receiver, a Lisp interpreter; held
out: a small language, make, a key-value store with transactions, a CPU scheduler, a heap allocator, a
JSON query engine), specs of 40 to 78 lines, about 320 to 355 hidden tests each. Every agent got the same
hard cap of 14 tool calls per batch of two programs, counting every call.

| Language | Task-runs | Passed all hidden tests | Silent wrong answers | Tool calls per batch (mean, cap 14) | Median minutes per task |
|---|---|---|---|---|---|
| yor | 24 | 24 | 0 | 9.7 | 3.4 |
| Python | 24 | 24 | 0 | 6.2 | 1.4 |
| TypeScript | 24 | 24 | 0 | 6.5 | 1.5 |
| Rust | 24 | 24 | 0 | 6.3 | 1.6 |
| *held-out only, each language* | 12 | 12 | 0 | | |

Minutes here are each agent's whole run divided by its two tasks. No agent went over the cap. All 24 yor
programs were written as draft `fn` with no proofs: with a tight budget, yor's agents spent their calls on
its interpreter's limits (call depth, fuel, no shadowing) instead of on verification. Per-run numbers:
[stats.txt](stats.txt) and `runs/r4-meta.json`.

## What happened

- Round 1, 24 short tasks (search, overflow, parsing, state machines): every language 24/24.
- Round 2, 16 harder tasks (UTF-8 validation, an expression evaluator with error priorities, bowling with
  validation, ISO weeks, base64 with canonical padding, digit-sum counting over 10^18): every language
  32/32. Every agent, in every language, wrote an independent reference and fuzzed against it.
- Between rounds yor gained if-expressions and recursive `pure fn`s (executable specs), and five traps
  agents hit were fixed (reserved effect words, huge allocations in property tests, a low step limit,
  WEAK verdicts from unsatisfiable random inputs, cvc5 "unknown" blocking `done`). Records, typed arrays,
  strings and for loops landed from a parallel branch.
- Round 3, 32 tasks including 16 very hard ones (cron with day-of-month/day-of-week rules, glob with
  classes and escapes, poker with jokers, CSV, full justification, a C-like expression language, a bank
  ledger, IBAN, business days, a regex engine, Omaha hi-lo, a tokenizer, an order book, ISBN): every
  language 64/64.

One thing only yor did: its agents copied each spec's stated input ranges into `requires`, and in round
3 those run-time checks rejected 16 hidden-test inputs that the harness had generated outside the specs
(for example hi = 10^18 + 3 where the spec says hi <= 10^18). The other three languages returned an
answer without noticing. The harness was fixed and every language rescored (see PROTOCOL.md).

On the hard tasks yor agents chose `proved` for 4 of 96 entry functions, `tested` for 65 and draft `fn`
for 27; their evidence was mostly the same differential testing the other agents used.

## Caveats

One model family; self-contained tasks with complete specs (round 4's programs are larger, but each is
still one file); agents allowed to run their own tests; tasks written by the same model family that solved
them. A tight tool budget was measured in round 4 and did not separate the languages either. A weaker
model, multi-file programs or tasks without an easy reference oracle might; none of those was measured.

## Reproduce

`python3 harness.py gen dev|heldout|harddev|hardheld|vhdev|vhheld|progdev|progheld` writes the hidden tests from the
references (deterministic seeds); `python3 harness.py score SET LANGUAGE DIR` scores a folder of solutions
(`<task id>.py|.ts|.rs|.yor`). Every agent's solutions, report and score are under `runs/`.
