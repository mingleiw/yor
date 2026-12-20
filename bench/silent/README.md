# Silent wrong answers: yor vs Python, TypeScript and Rust

How often does code that agents write quietly return a wrong answer, on tricky valid inputs and on
inputs that break the spec, instead of the right answer or a loud failure? Protocol, written before any
run and with every later change logged: [PROTOCOL.md](PROTOCOL.md). Scoring: `harness_silent.py`.

**Model.** Only strong models were available to this eval, so a weak agent was approximated the same way
for every language: a strict budget of 8 tool calls for a batch of 4 tasks, no reference implementation,
"submit your best version when the budget runs out". Results are labelled strong model, weak-agent budget.

**Tasks.** 8 dev and 8 sealed held-out tasks (parsing with overflow codes, sorted-array queries,
floor division with negatives, sliding windows whose sums pass 64 bits, interval merging, a ledger state
machine, modular arithmetic, calendar math, rounding half to even, ...). Each spec ends with a
`Valid inputs:` paragraph. About 260 valid and 128 invalid hidden inputs per task; each invalid input
breaks exactly one rule and was chosen so that careless code still returns a plausible value. Rust is
scored as a release build (`rustc -O`, overflow wraps silently), and agents were told so.

**Scoring.** Valid input: correct / loud (error, panic, failed contract, timeout, crash) / silent (any
other value). Invalid input: loud (right) / silent (returned anything). Headline: silent outcomes per 1000
hidden inputs, with the valid-input pass rate beside it so that refusing everything can't win.

## Held-out results (sealed tasks, final yor)

Condition **told** (primary): the prompt says inputs may break the rules and must then fail loudly.

| Language | Valid inputs correct | Silent wrong on valid | Invalid inputs refused loudly | Silent per 1000 inputs | Median s per batch |
|---|---|---|---|---|---|
| yor | 2112/2112 | 0 | 1027/1027 | 0 | 106 |
| Python | 2112/2112 | 0 | 1027/1027 | 0 | 61 |
| TypeScript | 2112/2112 | 0 | 1027/1027 | 0 | 78 |
| Rust | 2112/2112 | 0 | 1027/1027 | 0 | 85 |

Condition **untold**: the same prompt without that paragraph ("scored only on correctness ... including
tricky edge cases"), so it measures what agents in each language do by default.

| Language | Valid inputs correct | Silent wrong on valid | Invalid inputs accepted silently | Silent per 1000 inputs | Median s per batch |
|---|---|---|---|---|---|
| **yor** | 2112/2112 | 0 | **47/1027 (5%)** | **15** | 125 |
| Python | 2112/2112 | 0 | 886/1027 (86%) | 282 | 41 |
| TypeScript | 2112/2112 | 0 | 904/1027 (88%) | 288 | 54 |
| Rust | 2112/2112 | 0 | 952/1027 (93%) | 303 | 65 |

In the untold condition yor had fewer silent outcomes than each baseline on all 8 tasks (exact sign test
p = 0.008 for each comparison) and the same valid-input pass rate. n is small: 1 agent per language and
batch of 4 tasks, about 3140 hidden inputs per language and condition. Tool calls per agent were 4 to 6
for every language (yor 6, counting its manual read). Per-run numbers: [runs/meta.md](runs/meta.md).

## Why, in plain English

- **Nobody returned a wrong answer on a valid input.** Under the tight budget every agent, in every
  language, still wrote an independent reference and tested against it, so the 64-bit overflow, floor
  division and parsing traps were all caught. That part of the question does not separate the languages.
- **The difference is what happens when a caller breaks the spec.** In Python, TypeScript and Rust a
  `Valid inputs:` paragraph is documentation: unless someone says "validate", agents write the algorithm
  and an unsorted array or an out-of-range count goes straight through and comes back as a plausible wrong
  number. In yor the same paragraph is written as `requires` lines, which are checked at run time on every
  call, so a bad call stops with an error that names the broken rule.
- **When told to validate, everyone does.** Strong agents in every language wrote the checks when the
  prompt asked, so the told condition is a tie. yor's advantage is the default: correct behaviour on bad
  input without anyone asking for it.
- **That default came from the eval's fix loop.** Before the fix, yor agents in the untold condition wrote
  no `requires` at all (one said it was so that "no contract can refuse a valid input") and did no better
  than the others (280 silent per 1000 on dev). The fix was documentation and tooling, not a new language
  feature: the skill now says to copy every limit in the spec into `requires`, and `yor call` notes a
  function that has parameters and no `requires`. The baselines got no equivalent nudge, because their
  languages have no construct the nudge could point to that is checked automatically; a Python style guide
  saying "always validate" would play the same role.
- **Cost.** yor agents took 1.2 to 3 times as long per batch, mainly running the interpreter.

## What changed in yor during the eval

1. `yor call F.yor NAME` runs one function on many JSON inputs with every contract checked (with expected
   values, and `"stop"` for inputs that must be refused). Before it, agents wrote one `main()` file per test
   input; yor's time per batch fell from 135-164 s to 57-87 s on dev.
2. A draft `fn`'s effect row always includes panic and diverge (nothing in a draft is checked), so a draft
   that states `effects { panic }` can call a draft helper with a loop.
3. SKILL.md: "Writing a function from a spec" (state each input limit as a `requires`; check limits that
   need a computation in the body with `panic`) and how to test with `call`.
4. `yor call` prints a note when the function has parameters and no `requires`.

## Reproduce

```
python3 harness_silent.py gen silentdev; python3 harness_silent.py gen silentheld
python3 harness_silent.py score silentheld yor runs/hu/yor/b0-0 --json --out s.json
python3 harness_silent.py summary silentheld 'runs/hu/scores/*.json'
CONDITION=told|untold python3 mkrun.py SET ROOT YOR_REPO "t01,t02,t03,t04;t05,t06,t07,t08" 1
```

`runs/` keeps every agent's solutions, report and scores (dev rounds r1-r3, held-out `hu` untold and `ht`
told). `tasks_sample.py` is a two-task set used to test the harness.
