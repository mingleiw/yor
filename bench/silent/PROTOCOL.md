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
