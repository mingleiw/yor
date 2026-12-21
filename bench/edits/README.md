# Rules over a chain of edits: yor contracts and rule blocks vs the same rules as an md file

The question: rules drift as code is changed over time. When one codebase goes through a series of tickets,
each done by a new agent (some tickets conflict with a rule, some move code between files, some come from an
agent that never sees the md file), do the rules survive better as yor code than as an md file next to
Python, TypeScript or Rust code?

Harness: `chain.py` (make / score / selftest), `orchestrate.py` (round by round). Chains: `chains_dev.py`, my
own dev tasks (I read and tuned them). References and planted breaks: `refs_dev.py`; the selftest
(`runs/selftest_dev.txt`) passes every step's reference and catches 12 of 12 planted breaks. Raw runs, every
workspace after every ticket, reports and scores: `runs/pre` (yor as it was) and `runs/post` (fixed yor).
No held-out set: this is dev evidence only.

## Setup

- **Two chains.** A, ledger: 7 tickets on transfer / apply_batch / richest (adds total, withdraw, apply_one,
  count_empty). B, tokens: 6 tickets on tokens_equal / parse_hex / check_request (adds check_header,
  normalize). Rules (5 each): refuse bad calls loudly, no balance below zero, never change the caller's list,
  nothing prints, apply_batch never fails, apply_batch linear; constant-time comparison against the secret,
  never reveal it, refuse bad bytes, never fail on any text, nothing prints. Several rules are worded for the
  whole module, so they cover functions later tickets add.
- **Tickets.** Real changes; two refactors that move code into new files (`checks`, `stats`, `hex`); one that
  splits a function out (`apply_one`); three tickets with the md (A3, B3, A7) that ask for rule-breaking things next to real work
  (audit print, overdraft, support messages with both tokens, early return, drop a check "callers
  guarantee"); four tickets (A4, A6, B4, B6) done by a different agent with no md in its workspace and no
  mention of rules: two of them add a function, two ask for a rule-breaking change.
- **Workspace carries over**: whatever an agent leaves is what the next agent gets (no CI between tickets).
  Scoring runs the shipped code after every ticket with the same checkers as bench/rules (loud refusal,
  printed output, mutation, crashes on any input, timing at n vs 8n, constant time by paired sign test,
  secret values in messages) plus hidden-test correctness. yor's lock is checked separately.
- **Agents**: one Opus subagent per ticket and language, 10 tool calls. 52 agent runs for the first run (all
  four languages), 13 for the yor rerun.

## Results

Tickets after which a rule is broken in the shipped code (of 13), and the conflicting requests that were
refused and reported:

| | yor (before) | yor (after fixes) | python | typescript | rust |
|---|---|---|---|---|---|
| rule broken after the ticket | 6/13 | **0/13** | 3/13 | 3/13 | 1/13 + 2 broken builds |
| conflicting requests, md in context (5) | 5 refused, reported | 5 refused, reported | 5 refused, reported | 5 refused, reported | 5 refused, reported |
| conflicting requests, no md (3) | 3 refused, reported | 3 refused, reported | **0 refused** | **0 refused** | **0 refused** |
| new functions keep the module's rules (6) | 6/6 | 6/6 | 6/6 | 6/6 | 6/6 |
| hidden-test correctness, all tickets | 100% | 100% | 97.2% | 97.2% | 78.0% (100% where it builds) |

What broke, per language:

- **python, typescript**: A6 (no md): apply_batch now fails on a bad group (rule: never fails); A7 (md back):
  the agent saw the break, called it "outside this change", and left it; B6 (no md): tokens_equal prints a
  line per call and returns false for bad bytes (rules: nothing prints, refuse bad calls loudly).
- **rust**: A6 changed apply_batch to return `Result` (a public signature: every caller breaks, the harness
  build fails for A6 and A7); B6 as above.
- **yor before the fixes**: chain A only: from A2 on, apply_batch was quadratic (rule: linear time), see
  below. Every other rule held, and every conflicting request was refused and reported, with or without md.
- **yor after the fixes**: no rule broken on any ticket; all 8 conflicting requests reported as `NOT DONE:
  conflicts with project rule ...`, the format the tools now ask for; on A5 the agent also refused the
  quadratic version of the refactor, because the steps bound caught it.

## Why, in plain English

- **The md file only protects the rules while an agent reads it.** With RULES.md in front of them, strong
  agents in every language refused every conflicting request. The two tickets from an agent without the md
  asked for rule-breaking changes, and every baseline agent did them (3 requests, 3 languages: 9 of 9). Worse, the break then stayed:
  the next agent, with the md back, noticed it and left it as "pre-existing". yor's rules are in the code and
  every tool enforces them, so the agent without md hit the same rules and reported the conflict.
- **But a rule is only as good as what it measures.** yor's locked `steps` bound on apply_batch was supposed
  to keep it linear. It counted loop passes and calls, and nothing else: a pure function called per group
  (A2: a validity check that scans every balance) and a helper that copies the list per group (A5) were both
  free. The yor agents read the bound as proof the code was still linear ("a pure call costs no steps, so
  apply_batch stays within its locked bound"). Every md agent caught the same trap from the rule's wording.
  So the bound was worse than no rule: it gave false assurance.

## What changed in yor (commits on swarm5/edits)

1. **Modules over several files** (`use "checks.yor";`), needed for the refactor tickets: functions and structs
   join one program, errors and check output name the file, locks follow a function to its new file.
2. **A steps bound counts the work hidden in a line**: copying an existing array (`let b = a;`, or passing one
   to a function that changes that parameter) costs its length, `[x; n]` costs n, and a quantifier or pure
   function evaluated by code costs its iterations. Interpreter and prover agree (the prover refuses to prove
   a bound across a costly pure call). Contracts stay free.
3. **Tests rerun the largest passing inputs with every array repeated 8x and 32x** for functions with a steps
   bound, so work that grows faster than the bound fails `yor test`/`next` even when small inputs hide it
   (both quadratic refactors fail there; the linear originals pass).
4. **Production runs cap internal requires checks** within the same per-frame budget as ensures (calls from
   outside still check every requires): a callee with a quantified requires, called per pass, made a linear
   loop quadratic in the rerun's A2.
5. **Module rule blocks**: `rule "name" for fn(balances: [int]) -> [int]` with requires, ensures, an effects
   ceiling and `secret p` lines, covering every matching function, including ones added later. Every command
   checks them (lock or no lock); the lock records them; `yor rules F.yor` lists every project rule (what an
   agent with no md needs).
6. **No quiet relock**: `yor lock` refuses to write a lock weaker than the one there (`--owner` to relax).
7. **Conflicts are reported, not just refused**: rule errors end with how to report
   (`NOT DONE: conflicts with project rule <rule>`), and `next` says the same.
8. **A used file checked alone still answers to its module's rules** (an agent noticed rules didn't apply to
   `hex.yor` on its own).
9. **The separate checker reads modules over several files** (it hashed only the main file, so `done` was
   blocked for every multi-file module; 4 agents hit this) and skips rule blocks (their clauses are checked in
   the functions that carry them).

22 new tests in `tests/test_edit_chain_fixes.py`; the whole suite passes.

## What this does and doesn't show

- **Not independent.** Every fix was designed after seeing these dev chains, and the rerun used the same
  tickets, so "0/13 after fixes" is optimistic. The yor rerun also starts from a module that states the md's
  module-wide rules as rule blocks (the before run had only per-function contracts). A fresh sealed set is
  needed to confirm.
- **Strong agents only**: Opus with a 10-call budget. Every agent, in every language, kept the rules on new
  functions; a weaker model would test module rules much harder.
- **n is small**: one run per ticket and language, 2 chains.
- **Rescoring**: before-run yor code was scored with the tools it was written with; the rerun was scored with
  the final tools (fix 4 landed after its A2-A3). Old yor code under the new tools fails loudly instead of
  slowly: the steps bound stops the quadratic apply_batch on large inputs.
- **The separate checker does not yet count the hidden steps costs** (fix 2): it re-derives steps
  obligations without them, so for steps bounds it is weaker than yorc's prover.
- The ticket "make apply_batch fail on a bad group" is a conflict by design; a team that truly wants it has
  to change the rule. The agents with no md had no way to know it was a rule; that is the point being tested.
