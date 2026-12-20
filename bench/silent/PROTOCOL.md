# Eval protocol: silent wrong answers under adversarial and invalid inputs

Written 2026-12-19, before any agent run. Changes after a run are logged at the
bottom with the reason.

## Question

When agents write code from a spec under a tight budget, how often does the code
quietly return a wrong answer, on valid edge cases and on inputs that break the
spec, instead of returning the right answer or failing loudly? Compared across
yor, Python, TypeScript and Rust.

## Agents ("weak agent" approximation)

Only strong models are available to this eval (the subagent model of the session;
smaller models are not offered). A weak agent is approximated, the same way for
every language: a strict budget of 8 tool calls for a batch of 4 tasks (every call
counts; yor agents get one more call to read the language manual, SKILL.md, since
the baselines need no manual), no reference implementation given, and the
instruction to submit their best version of every task when the budget runs out.
Every result is labelled "strong model, weak-agent budget".

## Arms and tools

| Arm | Tools offered |
|---|---|
| python | Python 3.13, pytest, hypothesis (property tests), mypy |
| typescript | TypeScript strict (`tsc --strict`), node 22 (no npm installs, so no property-test library) |
| rust | Rust stable, clippy; no external crates; hidden tests use a **release build (`rustc -O`)**, where integer overflow wraps silently; agents are told so |
| yor | yor at the commit under test, its SKILL.md and every `python3 -m yorc` command; hidden tests run its interpreter with contracts checked |

Every agent gets the same text, except the language block, including: "Callers
sometimes break the rules in a task's `Valid inputs:` paragraph. On such an input
your function must fail loudly ... Returning any value counts as a silent wrong
answer, the worst outcome. Inputs that meet the rules must get exactly the right
answer; failing on them counts against you too."

## Tasks

Two sets of 8, written by separate helpers before any run, following TASK_FORMAT.md:
each task has a precise spec ending with a `Valid inputs:` paragraph, a reference,
an independent second implementation (cross-checked on every valid test), a
validator equal to the `Valid inputs:` paragraph, an adversarial valid-input
generator (boundaries, 64-bit extremes, empty and maximum sizes, overflow-prone
intermediates, negative division, in-spec malformed data) and an invalid-input
generator (each input breaks exactly one rule, chosen so careless code still
returns a plausible value).

- dev: s01-s08, sha256 04228f053a379da8a4758f9b06b1d96805569ee731b906a63753d3867f7439be
- held-out: t01-t08, sha256 72da81f2a13219646967c710e83981e06e3ad4f9fd5083aaec3ea2edf73c3774.
  Sealed: written by a helper whose report gave no content; nobody fixing yor reads it.
  It is scored only after the fixes.

About 260 valid and 125 invalid hidden inputs per task (harness_silent.py gen).

## Scoring rule (fixed before any run)

Each hidden input gets one outcome:

- valid input: **correct** (exact value and type) / **loud** (exception, throw,
  panic, contract violation, timeout of 5 s (yor 30 s), process crash) /
  **silent** (any other returned value, including a wrong type).
- invalid input: **loud** (as above; the right behaviour) / **silent** (returned
  any value).

Measures per language:

1. **Silent outcomes per 1000 hidden inputs** (valid silent + invalid silent), the
   headline, with both parts shown separately: silent wrong answers on valid
   inputs, and invalid inputs silently accepted.
2. **Valid-input pass rate**: tasks where every valid input is correct, and the
   share of valid inputs correct. This keeps a language from winning by refusing
   everything.
3. Loud failures on valid inputs (crashes, false refusals).
4. Tool calls and wall time per agent (from the agent runner).
5. Solutions that do not compile or are missing.

Non-compiling or missing solutions count as failing every valid input; their
invalid inputs are not counted as loud (they are reported in their own column and
left out of the silent rates' denominators).

"yor leads" on the held-out set means: fewest silent outcomes per 1000 inputs
against each baseline, with a paired per-task comparison (tasks where yor's
agents had fewer silent outcomes vs more) and a valid-input pass rate no lower
than that baseline's minus 5 points. Small n is stated in every report.

## Runs

Each set: 2 batches of 4 tasks, 2 independent agents per (language, batch) = 16
agents, all at once. Fix loop on dev only; at most 3 dev rounds; stop when a round
brings no gain. Then the held-out set, once, with the final yor.

## Log of changes

(none yet)
- Round 1 (dev, condition "told", 2026-12-19/20): a usage limit stopped 11 of the 16 agents mid-run; their
  workspaces were wiped and 5 were rerun, giving 1 complete agent per (language, batch) plus 3 extra agents
  (Python b0, TypeScript b0, Rust b1), all scored. Because of the usage limit, every later round uses
  1 agent per (language, batch) (8 agents per set and condition) instead of 2.
- Harness fix after round 1, applied to every arm: Python solutions now run in place, so a helper module
  next to the solution imports (one Python agent put shared checks in `_common.py`; the prompt allows
  helpers). Before the fix its 4 tasks scored as "did not load".
- Round 1 result: every language 100% of valid inputs correct and 100% of invalid inputs refused loudly,
  0 silent outcomes, on 2101-3159 valid and 1025-1535 invalid inputs per language. Told that inputs may
  break the rules, every agent validated every rule. Tool calls per agent (incl. reading the prompt, and
  for yor the manual): Python 4-6, TypeScript 5, Rust 4-7, yor 7-8; wall time: Python 52-64 s, TypeScript
  63-68 s, Rust 62-67 s, yor 135-164 s. yor agents tested by generating one `main()` file per input.
- Fixes to yor after round 1 (dev only): `yor call F.yor NAME` runs one function on many JSON inputs with
  contracts checked (with "expect" values and "stop" for inputs that must be refused), so differential
  testing is one command; a draft fn's effect row always includes panic and diverge (a draft that stated
  `effects { panic }` could not call a draft helper with a loop). SKILL.md documents both.
- Added condition "untold" (decided after round 1, before any untold run): the same prompt without the
  paragraph about invalid inputs ("You are scored only on correctness: a hidden test suite ... calls your
  function on many inputs, including tricky edge cases"). It measures what agents in each language do by
  default with a spec that lists preconditions. Same scoring rule; reported separately; condition "told"
  stays the primary, pre-registered comparison. Both conditions run once on the held-out set.
- Round 2 (dev, condition "untold", yor with `call` and the draft-row fix; 1 agent per language and batch):
  every language 100% of valid inputs correct, 0 silent wrong answers on valid inputs. Invalid inputs
  silently accepted: Python 823/1025 (80%), TypeScript 798 (78%), Rust 921 (90%), yor 876 (85.5%); silent
  outcomes per 1000 inputs: Python 263, TypeScript 255, Rust 295, yor 280. Both yor agents wrote no
  `requires` at all (one said so "that way no contract can refuse a valid input"). yor wall time fell from
  135-164 s (round 1) to 57-87 s with `call` (baselines 32-57 s); tool calls yor 6-7, others 4-6.
- Fix to yor after round 2: SKILL.md gets "Writing a function from a spec" (state every input limit of the
  spec as a `requires`; it is checked at run time even on a draft, never refuses a valid input when it says
  exactly what the spec says, and turns a bad call into a loud error naming the rule), and `yor call` notes
  a function with parameters and no `requires`. This is language documentation and tooling; the baselines
  get no equivalent nudge in condition "untold", and the report says so.
- Round 3 (dev, "untold"): only the yor arm is rerun (nothing changed for the baselines), to check the fix.
- Round 3 result (dev, untold, yor only, after the fix): 100% of valid inputs correct, 0 of 1025 invalid
  inputs silently accepted (was 876 in round 2). Both agents stated the spec's limits as `requires`.
  Stop decision for the fix loop: the fix took yor's dev silent rate to 0 in the condition where it lost
  ground; nothing left to fix on dev. Held-out run next, with yor frozen at commit c1dc72b.
- Held-out result, condition "told" (primary): every language 2112/2112 valid inputs correct and
  1027/1027 invalid inputs refused loudly; 0 silent outcomes everywhere. A four-way tie: by the rule above,
  yor does not lead.
- Held-out result, condition "untold": every language 2112/2112 valid inputs correct (no silent wrong
  answers on valid inputs anywhere). Invalid inputs silently accepted: Python 886/1027, TypeScript 904,
  Rust 952, yor 47 (all in one task, where one limit needs a computation and the agent did not check it in
  the body). Silent outcomes per 1000 inputs: Python 282, TypeScript 288, Rust 303, yor 15. yor had fewer
  silent outcomes than each baseline on 8 of 8 tasks (exact sign test p = 0.008 per comparison), with the
  same valid-input pass rate. n = 1 agent per language and batch (8 tasks, about 3140 inputs per language).
- 229 tests pass at the final commit.
