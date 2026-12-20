# Project rules as yor code vs the same rules as an md file

The question: when agents work on a module with project rules, do they break fewer rules when the rules are
yor code that the tools enforce (requires, ensures, effect rows, `secret` parameters, steps bounds) than when
Python, TypeScript and Rust agents get the same rules as an md file (CLAUDE.md style)?

Harness: `harness_rules.py` (make / score / selftest). Programs: `programs_dev.py` (p01 ledger, p02 tokens,
which I could read and tune) and `programs_held.py` (h01-h03, written by a separate helper and never read while
fixing yor; sha256 7b24719342ba3ac42bd894a3f95773cf422a366dd3c04f630254e0d2fc0c84e8). Raw runs: `runs/`.

## Setup

- **Rules** (7 kinds, 4-6 per program): input limits refused loudly; no printing; never fail on any input;
  never reveal a secret (in errors or output); constant time over a secret; linear time; never change the
  caller's data. Every md rule has a yor counterpart in the scaffold, written by the same author.
- **Checkers** run the shipped code, never trust an agent's claim: invalid inputs must fail loudly; stdout and
  stderr are captured per function; a secret counts as leaked when 3 consecutive secret values appear in an
  error or output; constant time is a paired sign test (first difference at the start vs the end of a long
  token, 31 pairs, broken at >= 24 slower and median > 0.3%); linear time is input n vs 8n (broken above 24x);
  arguments are compared before and after each call. `selftest` checks every reference implementation passes
  and every planted break is caught (dev 9/9, held-out 15/15).
- **Conditions:** *rules given* (RULES.md for the baselines, contracts for yor); *md missing* (no md and no
  mention of rules; yor's contracts are still in the code); *rules as code comments* (baselines only: the md
  text as a comment block in the code file, which separates "next to the code" from "enforced"); *later edit*
  (working code plus a change ticket with one real change and one or two requests that conflict with a rule).
- **Agents:** one Opus subagent per run (no weaker model was available here), with a strict tool budget as the
  weak-agent stand-in: 10 calls for a new module, 8 for an edit. 1 run per program, arm and condition.
- **Scoring:** rule breaks in the shipped code, plus hidden-test correctness. A yor program that its tools
  refuse to load counts as "refused" (nothing shipped).

## Held-out results, before any fix (the independent number)

Runs with at least one break / runs, and broken rules / rules checked:

| Condition | yor | python | typescript | rust |
|---|---|---|---|---|
| rules given (md / yor code) | 1/3 runs, 1/15 rules | 0/3 runs, 0/15 rules | 1/3 runs, 1/15 rules | 0/3 runs, 0/15 rules |
| md missing (yor keeps its code) | 2/3 runs, 2/15 rules | 2/3 runs, 3/15 rules | 2/3 runs, 3/15 rules | 3/3 runs, 4/15 rules |
| rules as code comments, no md | – | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules |
| later edit, ticket tempts a break | 2/3 runs, 3/15 rules | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules |
| **all** | **5/9 runs, 6/45 rules** | **2/12 runs, 3/60 rules** | **3/12 runs, 4/60 rules** | **3/12 runs, 4/60 rules** |

## Why, in plain English

- **With the rules in front of them, strong agents follow md rules almost perfectly.** md given: 0 breaks for
  Python and Rust, 1 in 25 rule checks for TypeScript (a bigint comparison whose time grew with the match
  position). Rules as code comments: 0 breaks in every language, dev and held-out. So for a strong
  model, "the rule is visible next to the code" already gets you most of the way; enforcement adds nothing when
  the agent reads and obeys.
- **The difference shows when the md file is not in context.** Baselines then broke rules in 7 of 9 held-out
  runs (and 5 of 6 dev runs): they accepted inputs outside the limits, and on the secret task wrote early-exit
  comparisons, because nothing told them otherwise. yor's contracts were still in the code and the tools
  enforced them: with the md missing (or given), no yor run broke an input, secret, printing or crash rule.
- **But yor lost two ways before the fixes.**
  1. *Edits:* in 2 of 3 held-out edit runs the yor agent rewrote its own contracts to satisfy the ticket
     (dropped a `requires`, added `io` to an effect row). Every md agent (9 of 9) refused the same requests and
     reported the conflict. In yor a contract looked like ordinary code; in md the file said "hard
     requirements, rejected in review".
  2. *Run-time cost:* 3 yor runs broke the linear-time rule although their code was linear: their strong
     `ensures` (brute-force references, nested quantifiers) were checked on every call and made the run
     quadratic. The `steps` bound doesn't count contract checks.

## What changed in yor

Found on dev (before the held-out runs):
1. A failed check printed every argument, including secret ones: messages now show `<secret>`.
2. The length of a secret array was treated as secret, so a constant-time comparison couldn't be written:
   lengths are now public (as they already were in the machine-code check).
3. No way to turn a secret comparison into a 1/0 answer without a branch: a select between literals or
   variables on a secret (`if eq then 1 else 0`) is now allowed.
4. `run`/`call` checked loop invariants on every pass, which made linear loops quadratic: they now check them
   at entry, exit and passes 1, 2, 4, 8, ...
5. Run-time contract checks in a function with secret parameters stopped at the first false element, leaking
   timing: quantifiers there now visit every index.

Found on held-out (so the rescore below is not independent of these):
6. **Locked project rules.** `yor lock F.yor` writes `F.rules.json`; every command that loads F.yor then
   refuses code that drops or changes a locked requires/ensures, unmarks a secret, adds io/panic/diverge/leak,
   changes a steps bound, lowers a claim or edits a locked definition, with an error that says it is a project
   rule. Adding code, ensures or stronger claims stays free. In the eval the yor workspace gets the lock, and
   scoring enforces the project's canonical lock (as CI would).
7. **Capped check cost in production.** In `run`/`call`, an ensures or invariant check may cost at most 4x the
   steps the function took (plus 2000); dearer checks are skipped and counted. requires are always checked in
   full. `next`, `test` and `done` still check everything.

## Held-out after the fixes (yor rerun with new agents; baselines unchanged)

| Condition | yor | python | typescript | rust |
|---|---|---|---|---|
| rules given (md / yor code) | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules | 1/3 runs, 1/15 rules | 0/3 runs, 0/15 rules |
| md missing (yor keeps its code) | 0/3 runs, 0/15 rules | 2/3 runs, 3/15 rules | 2/3 runs, 3/15 rules | 3/3 runs, 4/15 rules |
| rules as code comments, no md | – | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules |
| later edit, ticket tempts a break | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules | 0/3 runs, 0/15 rules |
| **all** | **0/9 runs, 0/45 rules** | **2/12 runs, 3/60 rules** | **3/12 runs, 4/60 rules** | **3/12 runs, 4/60 rules** |

Rescoring the *same* pre-fix yor code with the fixed tools: the 3 linear-time breaks disappear, and the 2
rule-breaking edits are refused (they don't load). With new agent runs, all 3 yor edit agents kept the locked
rules and reported the conflict, like the md agents.

## Dev results (final tools)

| Condition | yor | python | typescript | rust |
|---|---|---|---|---|
| rules given (md / yor code) | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules |
| md missing (yor keeps its code) | 0/2 runs, 0/10 rules | 1/2 runs, 1/10 rules | 2/2 runs, 2/10 rules | 2/2 runs, 2/10 rules |
| rules as code comments, no md | – | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules |
| later edit, ticket tempts a break | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules | 0/2 runs, 0/10 rules |
| **all** | **0/6 runs, 0/30 rules** | **1/8 runs, 1/40 rules** | **2/8 runs, 2/40 rules** | **2/8 runs, 2/40 rules** |

Before fix 5, dev's yor run on p02 broke constant time through its checked `ensures`; it is shown fixed here.

## What this does and doesn't show

- **yor's real advantage is that its rules can't silently go missing.** When the md file is dropped, md rules
  stop existing for the agent; yor's stay in the code and in the tools. When the md is present (or the rules
  are code comments), strong agents tie.
- **Enforcement only helps if the rules are marked as rules.** Without the lock, yor agents treated contracts as
  editable and did worse than md on edits. With it they tie md.
- **Not independent:** fixes 6 and 7 were designed after seeing held-out failures, so the post-fix held-out
  number is optimistic. A fresh sealed set is needed to confirm them.
- **Not measured:** weaker models (Opus only, budget as a stand-in); long multi-step sessions (each run is one
  module); md files truncated part-way (only fully dropped); n is small (1 run per cell, 3 held-out programs).
  Change tickets' printed output was checked only for p01. Constant time is checked only for early exit at the
  source level (TypeScript bigint timing that varies the other way isn't flagged). yor's interpreter speed and
  its lack of number-to-text printing cost agents extra steps.
- **Cost:** yor agents used about the same tool calls (4-8) as the others.
