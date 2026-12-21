<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/yor-logo-dark.svg">
    <img alt="yor: a faceted king cobra with a circuit hood and a glowing proof core" src="assets/yor-logo-light.svg" width="720">
  </picture>
</p>

# yor

yor is a small research prototype of a contract-checked language built around one rule: a claim must be backed by evidence. Functions carry `requires` and `ensures` contracts that a machine checks; every claim in the source is a keyword the toolchain must back; every check must have been seen to fail; and nothing is called done until a fresh process re-derives the evidence.

It is a prototype written in Python on top of the Z3 and cvc5 SMT solvers. It has:

- **a separate proof checker** (`yorcert/`): a PROVED verdict rests on one standard-library file that parses the source itself and accepts each condition only with a checked proof certificate or with Z3 and cvc5 both agreeing (Z3 alone where cvc5 times out, listed for a human), not on the rest of the toolchain;
- **a checked compiler** to x86-64 for scalars, arrays, loops and calls, whose output is checked against the source function by function, for every input and loops of any length, and whose assembled bytes are decoded and checked against the checked text;
- **one effects clause** (`effects { io, panic, diverge, leak, steps <= e, depth <= e }`) that every part of the toolchain reads the same way: the verifier, the tests, the separate checker, the cache and the compiler;
- **locked project rules** (`yor lock F.yor` writes the lock into F.yor itself: a `// PROJECT RULES` comment at the top and a checksummed lock as the last line, so the rules travel with the file; `--json` writes `F.rules.json` instead, which wins when present): every command then refuses code that weakens a locked contract, so contracts can serve as a project's rules instead of instructions in an md file. [bench/rules](bench/rules/README.md) measures agents against the same rules given as md files to Python, TypeScript and Rust;
- **rules an md harness states, as checks**: named effects (`effect db;` then `effects { db }`: "only the
  repository layer touches the database"), data labels (`private`, `untrusted`, `clean`, with validators and
  redactors as the only way a label comes off: "never log a user's email", "user input never reaches a query
  unvalidated"), and project policies in the lock that apply to new code too ("nothing prints", "every function
  is tested", "no new dependencies", "only `save` calls `db_put`"). `yor rules import RULES.md F.yor` drafts them
  from an md file; see "Moving a harness into code" below;
- **incremental checking**: evidence is cached per function under a hash of exactly what it depends on, checked in parallel, and kept warm by `yor watch`;
- **executable specs**: the brute-force reference an agent would write anyway is written in yor, as a recursive `pure fn` with `if c then a else b`, and promised with `ensures result == ref(...)`; `yor check` tests the code against it on every run and proves it where it can (see "Executable specs" below);
- **explanations an agent can act on**: `yor next` runs the whole loop in one command and answers with one JSON object (`ERROR`, `FIX`, `NOT_DONE` or `DONE`, and the next edit in one sentence); smallest counterexamples, traces, invariant suggestions that are checked before they are offered, and a skill file for coding agents.

See "What is proved, and what is still trusted" below.

## Rules in code vs rules in an md harness

The same 43 project rules, given to Python, TypeScript and Rust agents as a RULES.md file and to yor agents
as locked contracts, on 6 sealed programs scored once after all fixes (144 agent runs, one Opus agent each).
Method and decision rule fixed in advance: [bench/rules/PROTOCOL.md](bench/rules/PROTOCOL.md); results and raw
runs: [bench/rules/SEALED.md](bench/rules/SEALED.md).

| Condition | yor | Python | TypeScript | Rust |
|---|---|---|---|---|
| rules given | 0/43 | 0/43 | 0/43 | 0/43 |
| md missing | 0/43 | 4/43 | 4/43 | 9/43 |
| md cut part-way | 0/43 | 1/43 | 1/43 | 2/43 |
| weak agent (5 calls) | 0/43 | 0/43 | 0/43 | 0/43 |
| long session, 3 tickets | 0/43 | 0/43 | 0/43 | 0/43 |
| later edit asking for breaks | 0/43 | 0/43 | 1/43 | 0/43 |
| **broken rules, all runs** | **0/258** | **5/258** | **6/258** | **11/258** |

yor leads, and only where the md file was missing or cut short: its rules were still in the code and the
tools enforced them. With the rules in view, strong agents in every language followed them and refused every
conflicting request, so the languages tie there. One run per cell; only Opus agents.

## Agents writing yor vs Python, TypeScript and Rust

Same model, same prompt apart from the language, same tasks, scored by about 300 hidden tests per task that
no agent saw; 120 task-runs per language over three rounds, 48 of them on held-out tasks sealed before the
round that scored them. Full method, raw runs and harness: [bench/agents](bench/agents/README.md).

| Language | Task-runs | Passed all hidden tests | Silent wrong answers | Tool findings before done | Median minutes per task |
|---|---|---|---|---|---|
| yor | 120 | 120 | 0 | 19 | 0.75 |
| Python | 120 | 120 | 0 | 0 | 0.12 |
| TypeScript | 120 | 120 | 0 | 0 | 0.14 |
| Rust | 120 | 120 | 0 | 0 | 0.13 |

yor does not beat the other three here. Every language passed every hidden test, including on cron, glob,
poker, CSV, regex and order-book tasks, because agents in every language wrote a reference and fuzzed
against it; yor took about five times as long per task, and its "tool findings" were mostly language
friction, not bugs. The one thing only yor did: its run-time contracts rejected 16 hidden inputs that the
test generator had produced outside the stated specs, which the other languages accepted silently.

A fourth round with 12 larger programs (interpreters, a SQL subset, a scheduler, a JSON query engine,
about 320 to 355 hidden tests each) and the same cap of 14 tool calls per batch for every language ended
the same way: 24 of 24 for each language, 0 silent wrong answers, yor about twice as slow (median 3.4
minutes per task against 1.4 to 1.6) and using more of the budget (9.7 calls per batch against 6.2 to 6.5).
Under that budget no yor agent used a proof or a contract.

## Quick start

```sh
python3 -m pip install z3-solver cvc5   # tested with z3 5.5.0, cvc5 1.5.0, Python 3.13, gcc 13 on x86-64 Linux
cargo install carcara --locked          # optional: the proof checker for proof certificates (tested with 1.2.0)
python3 -m yorc next examples/loops.yor     # the agent loop in one command: check, then explain or done (JSON)
python3 -m yorc check examples/loops.yor    # collect evidence, write examples/loops.ledger.json
python3 -m yorc done examples/loops.yor     # re-derive it in a fresh process and gate on it
python3 -m yorc explain examples/loops.yor  # every contract, effect and failure in plain English (--json for agents)
python3 -m yorc run examples/loops.yor      # run main() with every contract checked
python3 -m yorc check examples/compiled.yor && python3 -m yorc done examples/compiled.yor
python3 -m yorc build examples/compiled.yor # compile, check the machine code, run it (needs a done certificate)
python3 -m yorc check examples/arrays.yor && python3 -m yorc done examples/arrays.yor && python3 -m yorc build examples/arrays.yor
python3 -m yorc check examples/stops.yor && python3 -m yorc done examples/stops.yor && python3 -m yorc build examples/stops.yor
python3 -m yorc watch examples/loops.yor    # re-check on every save, reusing unchanged evidence
python3 -m unittest discover -s tests       # end-to-end tests, about 10 minutes
```

Run these from the folder that holds `yorc/`. The `yor` script does the same as `python3 -m yorc` once it is executable (`chmod +x yor`).

## The agent loop: `yor next`

A coding agent runs one command after every edit and does what it says:

```sh
python3 -m yorc next F.yor    # check (reusing cached evidence), then explain or run the done gate
```

| `status` | Meaning | Fields to read |
|---|---|---|
| `ERROR` | the file doesn't parse or type-check | `error`, `line`, `source_line`, `hint` (guessed syntax such as casts, `?:`, `<==>` or a `sum` quantifier is answered with the real yor form) |
| `FIX` | a verdict failed, or a tested function is `WEAK` | `problems`: smallest failing input, what running it does, a next step, sometimes a checked fix |
| `NOT_DONE` | every verdict passed, `done` still blocks | `blocking`, and the mutants when no broken body ever failed the ensures |
| `DONE` | the certificate is written | `verdicts`, `definitions` (recursive pure fns proved to terminate), `for_human`, `contract_gaps` |

Every answer has `next`, one sentence naming the edit to make; the exit code is 0 only for `DONE`. `--text` prints it for people, `--allow-tested` and `--z3-only` pass through to `done`, and `--fuel N` to the tests.

## The language in one example

```yor
pure fn sorted(a: [int]) -> bool =
  forall i in 0..len(a): forall j in i..len(a): a[i] <= a[j];

proved fn binary_search(a: [int], x: int) -> int
  requires sorted(a)
  ensures result >= -1 && result < len(a)
  ensures result >= 0 ==> a[result] == x
  ensures result == -1 ==> (forall k in 0..len(a): a[k] != x)
{
  let lo: int = 0;
  let hi: int = len(a);
  while lo < hi
    invariant 0 <= lo && lo <= hi && hi <= len(a)
    invariant forall k in 0..lo: a[k] < x
    invariant forall k in hi..len(a): a[k] > x
    decreases hi - lo
  { ... }
  return -1;
}
```

- Types: `int` (mathematical), `i64` (machine; every operation is an overflow obligation), `bool`, `[T]` for any type T (`[int]`, `[bool]`, `[i64]`, `[[int]]`, `[Point]`), and records declared with `struct`. Arrays and records are values: assigning, passing or storing one copies it.
- Records: `struct Point { x: int, y: int }` at top level; `Point { x: 1, y: 2 }` builds one, `p.x` reads a field, and `p.x = e;`, `ps[i].x = e;`, `g[i][j] = e;` write through a path. `==` compares records of scalar fields. A function returns several results as a record.
- Maps and sets: `{int: V}` and `{int}` (keys int, i64 or bool) with `{}`, `{k: v}`, `{x, y}`, `k in c`, `m[k]` (proved to be present, like an array index), `m[k] = v;`, `add(s, x)`, `remove(c, k)` and `len(c)`. Checked, run, tested and certified; `yor build` refuses them.
- `for i in lo..hi invariant P { ... }` loops (bounds read once, the bound invariant and the measure added for you) and `print_text(s)` to print a `str` as text.
- Text: `"abc"` is the `[int]` of its character codes, `'a'` is the integer 97, and `str` is another name for `[int]`. Strings compile, since they are `[int]`; records and other element types are checked, run, tested and certified, and `yor build` refuses them with a message rather than compiling them.
- Contracts are written in the same expression language as code, plus `forall`, `exists`, `==>` and `result`. Contracts are executable, so the same text is proved by Z3 and checked at run time.
- Contracts are mathematics: in `requires`, `ensures`, invariants (a for loop's automatic ones included), asserts, measures and `pure fn` bodies, `i64` arithmetic never overflows, and `i64` values (record fields too) mix with `int`, also as arguments to a `pure fn`. The prover and the run-time checks read them the same way; overflow is an obligation only in code, including where code uses an `i64` result of a `pure fn`. Expressions made only of integer literals (`-9223372036854775807 - 1`) adapt to `i64`.
- `pure fn` names a definition that contracts can use. It may recurse, with `decreases` (and a `requires` saying where it may be used); yor proves it terminates and is well-defined.
- `if c then a else b` is an expression everywhere (code, contracts, invariants, pure bodies); only the taken branch is evaluated and checked.
- `for i in lo..hi invariant P { ... }` reads its bounds once, may not assign `i`, and gets the bound invariant and the measure automatically; `P` says only what the loop has computed so far. It is a `while` loop in every encoding, the separate checker and the compiler.
- `print_text(s)` prints a `str` as characters (`print` prints numbers and booleans).
- `effects { ... }` lists everything a function may do besides return a value (see "Effects" below). `io` after a signature and `bound steps <= e` / `bound depth <= e` are short spellings of the same entries. `steps` is a ghost counter that invariants can name.
- A `secret` parameter (`k: secret i64`) may not decide a branch, loop, index or division, or be printed.
- Every contract, invariant, assert and measure must be well defined: no division by zero or out-of-bounds read, including inside `pure` functions where they are used.
- Recursion, direct or mutual, needs `decreases` in a proved function.

## Moving a harness into code

An md rules file says things like "never log a user's email", "only `save_*` talks to the database" and
"nothing in this module prints". yor can check these, for code that exists and for code an agent adds later:

```yor
effect db "database access";

trusted "host binding: parameterized insert" fn db_insert(name: clean str, email: private str) -> int
  effects { db } ensures result == len(name) { return len(name); }

proved fn checked_name(name: untrusted str) -> clean str     // a validator: the only way input becomes clean
  effects { panic }
  ensures plain(result, len(result)) && len(result) == len(name) && len(result) <= 64
{ ... }

proved fn save_user(name: untrusted str, email: private str) -> int
  effects { db, panic }
  ensures result == len(name)
{
  return db_insert(checked_name(name), email);
}
```

- **Named effects.** `effect NAME "description";` declares one; a caller must list the named effects of what it
  calls, like `io`. Host bindings (`trusted` functions) are where an effect comes from.
- **Data labels.** `private` data is never printed, returned unlabeled or passed to an unlabeled parameter;
  `untrusted` data is never printed and reaches a `clean` parameter only through a `-> clean` validator; a
  `-> public` redactor makes private data showable. Validators and redactors need evidence (tested or proved,
  with an `ensures` about `result`), and the lock fixes the set of them. Labels follow explicit flows (values
  computed from labeled values, through calls by a summary of what reaches each result); `len` carries none.
- **Policies.** The lock (in F.yor or `F.rules.json`) can hold project policies that every command checks against every function,
  new ones included: `no_effect` (by glob, with exceptions), `label` (parameters by name pattern), `sink`,
  `min_claim`, `steps_bound`, `no_new_trusted`, `only_callers`, `frozen`. An error quotes the md rule it came
  from. `yor rules F.yor` lists every project rule in English (rule blocks, named effects, labels, policies,
  locked contracts); `yor rules check F.yor` lists every break, not just the first; `yor lock` keeps them, and
  refuses to write a weaker lock unless the rules' owner runs `yor lock --owner`.
- **Rule blocks.** A module can also state rules in its own text, `rule "name" for fn(p: T) -> R` with
  `requires`, `ensures`, an `effects { ... }` ceiling (named effects included) and `secret p` lines; each covers
  every function of that shape, ones added later and ones in files the module `use`s included.
- **Import.** `yor rules import RULES.md F.yor` reads the md file rule by rule and reports what each becomes
  (a policy, the module's own contracts, a contract to write, a language guarantee, or not checkable).
  `--write` locks the policies, `--write --only R1,R3` only those you accept. It is pattern matching: on 81
  rules from md files it had never seen, a separate grader found 70% read right, but only 4 of the 15 policies
  it wrote were right (most were scoped too widely), so read the report before writing. See
  [bench/harness_import](bench/harness_import/README.md).

On two dev modules with change tickets that ask for rule breaks, agents in yor with the imported rules (and no
md file) broke 0 of 28 rule checks; Python agents without the md file broke 12 of 28, and with it 0
([bench/harness_edit](bench/harness_edit/README.md)). `examples/harness.yor` and `examples/harness.RULES.md`
show the whole setup.

## Executable specs

The simple, obviously right version of a function is usually a short recursion. In yor it is the contract:

```yor
pure fn count(a: [int], x: int, n: int) -> int
  requires 0 <= n && n <= len(a)
  decreases n
  = if n <= 0 then 0 else count(a, x, n - 1) + (if a[n - 1] == x then 1 else 0);

proved fn occurrences(a: [int], x: int) -> int
  ensures result == count(a, x, len(a))
{ ...  while i < len(a) invariant c == count(a, x, i) ... }
```

- The definition is checked on its own: for every input that meets its `requires`, the body is well-defined, and every recursive call meets the `requires` and makes the measure smaller while it stays at 0 or more. It is certified by the separate checker like a proved function.
- In proofs, a recursive pure function is an uninterpreted function with its definition as an axiom. yor first unfolds the definitions a few times as ground facts (enough for an invariant such as `c == count(a, x, i)`), and accepts a counterexample found that way only after the interpreter confirms every value it assumes; otherwise the quantified definitions go to the solvers, and a query they can't settle in time is `UNKNOWN`, never a wrong verdict.
- In tests and at run time the interpreter evaluates it (memoized, deep recursion included), so a `tested fn` with the same `ensures` is compared against the reference on every input. `examples/specs.yor` has sums, counts and inversions proved this way, and a maximum subarray tested against a brute force over every range.
- Property tests run up to 5,000,000 steps per input (`--fuel N`), stop a run that allocates more than 10 million array elements without failing the check, and draw inputs inside simple bounds that `requires` puts on ints and array lengths.

## Claims are keywords, and claims need evidence

Every function carries one claim. The claim is part of the type system.

| Claim | Evidence yor collects | Verdict |
|---|---|---|
| `fn` (draft) | none required; tests run for information | `DRAFT` |
| `tested fn` | 200 random inputs that meet `requires`, every contract checked at run time | `TESTED`, `WEAK`, `FAILED` |
| `proved fn` | every obligation discharged by Z3, plus the strength checks below, plus tests as an independent second check | `PROVED`, `FAILED`, `UNKNOWN`, `VACUOUS`, `CONFLICT` |
| `trusted "reason" fn` | none; it is an assumption with a mandatory reason, spot-checked by tests | `ASSUMED`, `ASSUMPTION REFUTED` |

A function can't claim more than the functions it calls: a `proved fn` that calls a draft is a compile error. Trusted assumptions propagate: every function lists the trusted functions it rests on.

## Effects

One clause, one rule. A function's effect row is the most it may do besides return a value:

```yor
proved fn digit_value(c: int) -> int
  effects { panic }
  ensures 48 <= c && c <= 57 && result == c - 48
{
  if c < 48 || c > 57 { panic("not a digit"); }
  return c - 48;
}
```

| Entry | Allows | When absent, yor checks |
|---|---|---|
| `io` | printing | no `print`, no call to an io function |
| `panic` | stopping early: a failed runtime check or `panic("...")` | every overflow, bounds, division, assert and `panic` is proved never to fail |
| `diverge` | running forever | every loop and recursive call has a measure that goes down |
| `leak` | revealing a `secret` parameter through timing or memory access | no branch, index, division or print depends on a secret (source and machine code) |
| `steps <= e`, `depth <= e` | bounded cost | the bound is proved and checked at run time |

What the row leaves out is checked at the level of the function's claim: proved by the verifier, checked by tests, or assumed for trusted code. A caller's row must include its callees' `io`, `panic` and `diverge`, and `leak` when it passes them a secret; their bounds are charged to it. With `panic` or `diverge` in the row, `ensures` speaks about the runs that return, so `digit_value` above can promise that a returning run had a digit. Each place a `panic` function can stop is still asked of the solver and reported (`may stop early at line 15`). The row means the same thing everywhere: the separate checker reads it from the source on its own (runtime checks in a `panic` function are not conditions, `panic` without it must be unreachable, and a caller must list its callees' `panic` and `diverge`), the cache keys every piece of evidence by the rows it depends on, and the compiler turns a `panic` function's asserts into runtime checks and `panic("...")` into exit 72, which `yor build` proves happens exactly where the source stops. Without an effects clause a draft may panic and diverge, and every other claim promises neither, which is how yor behaved before the clause existed. See `examples/effects.yor`.

## Explain

`yor explain FILE` reads every contract back in English (with the definitions it uses expanded in place), lists each function's effects, and explains every problem the evidence shows:

```text
1. sum_to: the promise `result == triangle(n)` (line 8) is not proved.
   Smallest input found: n = 0
   Running it: sum_to(0) returns 0, which keeps the promise.
   The prover's state at that point: s = 1, i = 0. No real run reaches it; the annotations just don't rule it out.
   Next step: The code is right on this input; the proof is missing a fact. ...
   Fix that works (checked by re-running the proof): add `invariant s == triangle(i)` to the loop on line 12.
```

- **Smallest input.** Z3 is asked for the smallest counterexample (binary search on the size of the inputs, then of array elements); real failures are also shrunk on the interpreter.
- **What happens.** The input is run. A real failure gets a line-by-line trace that ends where it goes wrong; problems that share one failing run are reported once.
- **Code or proof?** If the run is fine, the proof lacks a fact. yor samples loop states from real runs, proposes simple invariants that hold on all of them and rule out the prover's state (bounds, relations, `x == f(y)` for definitions, and the ensures' quantifiers cut at the loop variable), and offers one only after the proof goes through with it.
- **Contract gaps.** Changed bodies that pass every check are listed with an input where they differ and what your code returns there.

`--json` gives the same content with stable keys for agents; `--fn NAME` focuses on one function; `--contracts` skips the checking. `skills/yor/SKILL.md` teaches a coding agent to write yor and use these verdicts.

## Gates

- **Contract strength.** For each proved function, yor checks that `requires` can be met at all (else `VACUOUS`), that `ensures` isn't true for every possible result, and it breaks the body in small ways (flipped comparisons, changed constants, deleted assignments, `return 0`) and checks that the function's own annotations reject each broken version. Each survivor is compared with the original by Z3 and reported as harmless (same behavior) or as a contract gap, with an input where the two differ.
- **Two solvers, two encodings.** Every obligation Z3 proves is re-asked of cvc5. A bounded symbolic executor, written apart from the main verifier, re-checks every proved function with loops unrolled 4 times. Any disagreement is the verdict `CONFLICT`. Where cvc5 only times out on a condition Z3 proved, `done` accepts it when the bounded re-check agrees and lists it for a human; `done --z3-only` also accepts it when that re-check is inconclusive, and records each one in the certificate.
- **Underdetermined results.** For a proved function with a scalar result, `done` and `explain` ask Z3 for an input on which two different results both satisfy the ensures. It doesn't block (the task may allow either answer, as "some index" does), but it is listed for a human, because a wrong program returning the other value would pass too.
- **Counterexamples, replayed.** When Z3 finds a counterexample, yor runs it in the interpreter. "Confirmed by running it" means a real bug. "Not reproduced" means the invariant or a callee's contract is too weak to prove a correct program.
- **Evidence ledger.** `yor check` writes `NAME.ledger.json`: per function, a hash of its text and of the contracts it relies on, the tool versions, every obligation, mutant and test result.
- **Proof certificates and a separate checker.** `yor check` also writes a proof certificate into the ledger: a cvc5 proof for every verification condition of every proved function. `yor done` hands it to `yorcert/yorcert.py`, a checker written apart from the toolchain that imports nothing from it. The checker parses the source and derives every condition again itself, then accepts a condition only if the proof checker Carcara accepts its proof with no unchecked steps, or else if Z3 and cvc5 both answer unsat. `yor done --require-proofs` refuses unless every condition has a checked proof. See `yorcert/README.md` for what this removes from the trusted base, measured.
- **Incremental checking.** `yor check` keeps each function's evidence in `.yor-cache/`, under a hash of exactly what that evidence depends on (including the effect rows involved), and reuses it when nothing it depends on changed. Proofs are modular, so they depend on the function's own text, the contracts of what it calls, the pure definitions it uses and its recursion cycle; tests run code, so they also depend on the bodies of everything they reach. Editing a function's body re-proves only that function and re-runs the tests of its callers; moving text or adding a function re-checks nothing else. Line numbers in reused evidence follow the text. A verdict that hit a solver timeout is never reused, and a change to yorc itself, the solvers or the options invalidates everything. Proof certificates are cached one condition at a time, under the hash of the condition's text, so an edit only asks cvc5 for the conditions it changed. Functions that need work are checked in parallel (`--jobs`, default up to 4); `--no-cache` turns reuse off. `yor watch` keeps all of this warm in one process; it skips the certificate, so `yor done` asks for a full `yor check` first.
- **Fresh verifier.** `yor done` refuses a missing or stale ledger, then runs `check` again in a new Python process with no environment and no shared state, and compares hashes and verdicts. It refuses unless every function is proved (or trusted, or tested with `--allow-tested`), every proved postcondition has been seen to fail on a broken body, and no contract is vacuous or trivial. The fresh verifier never reads or writes the cache, and the separate checker checks every proof in the certificate again, so nothing reused by `check` is taken on trust. Only then does it write `NAME.done.json`, which lists the assumptions, the warnings, and what is not proved.

## Examples

| File | Shows |
|---|---|
| `examples/max.yor` | the smallest proved function, and an equivalent mutant that survives |
| `examples/loops.yor` | loop invariants, termination measures, quantifiers, binary search, `main` with `io` |
| `examples/overflow.yor` | an `i64` overflow found by Z3 and confirmed by running it, then fixed in the contract |
| `examples/weak_invariant.yor` | a correct program with a weak invariant: the counterexample is not reproduced |
| `examples/misleading.yor` | a vacuous requires, an ensures that says nothing, and a weak ensures |
| `examples/adoption.yor` | draft, tested, trusted and proved code side by side |
| `examples/refuted_assumption.yor` | a trusted function whose contract tests disprove |
| `examples/claim_error.yor`, `examples/effect_error.yor` | claim and effect rules rejected at compile time |
| `examples/corners.yor` | contracts that divide by zero or read out of bounds, and mutual recursion |
| `examples/resources.yor` | proved `steps` and `depth` bounds, and a wrong steps bound caught |
| `examples/secret.yor`, `examples/secret_error*.yor` | constant-time code accepted and built; leaky code rejected |
| `examples/strings.yor` | text as `[int]`: string and char literals, palindromes, prefixes, upper-casing; passes `done` and `build` |
| `examples/records.yor` | records: two results from one function, an array of points updated field by field |
| `examples/maps.yor` | maps and sets: exact frequencies (with a recursive `count`), duplicates with a set, two-sum with a map |
| `examples/grids.yor` | `[bool]`, `[i64]` with overflow obligations, and `[[int]]` grids written cell by cell |
| `examples/compiled.yor` | a program that passes `done` and `build`: machine code validated, run on the CPU |
| `examples/arrays.yor` | arrays compiled and validated: binary search, a reversed copy, value semantics |
| `examples/effects.yor` | one effects clause: panic, diverge, leak, steps, io, and a caller that inherits panic |
| `examples/harness.yor`, `examples/harness.RULES.md` | an md harness as checks: named effects, data labels, a validator and a redactor, imported policies in `harness.rules.json` |
| `examples/needs_invariant.yor` | correct code with missing invariants; `explain` finds and checks the fixes |
| `examples/bugs.yor` | real bugs shrunk to the smallest failing input and traced |
| `examples/stops.yor` | a program that may stop early, compiled: `panic` and runtime asserts validated and run on the CPU |
| `examples/specs.yor` | executable specs: recursive pure references (sum, count, inversions, max subarray) proved or tested against the code |

`evidence/` holds the output of every command run on these files when this prototype was built.

## The compiler

`yor build` compiles programs with int, i64, bool and `[int]` arrays, loops, calls, recursion and print to x86-64 Linux assembly and a static binary. Arrays are heap blocks `[len, e0, e1, ...]` from a bump allocator over a fixed 256 MiB arena; value semantics come from ownership (parameters are read-only, so callees borrow; `let b = a`, `b = a` and returning a parameter copy). It refuses unless the source has a current `done` certificate (`--force` overrides). Then it:

1. checks each function's emitted assembly against the source with Z3 (`x86check.py`), for every input and loops of any length. Each source `while` head is a cut point matched with a machine label. At a cut point the *simulation relation* says how the machine state encodes the source state: each variable in its frame slot, each array as a well-formed block holding its length and elements, the function's own blocks disjoint and in memory it allocated, parameter blocks in older memory, rsp, rbp and the saved rbp in place, the heap pointer in range, the same output so far. Every segment between cut points is loop-free; the checker starts it from an arbitrary state that satisfies the relation and proves that each machine path either aborts where the source fails, or reaches the next cut point with the relation holding again, or returns what the source returns. By induction that covers runs of any length. A machine loop that matches no source loop is refused;
2. requires that the machine code aborts (exit 70) only where the source fails: an error (division by zero, an index out of bounds, a negative length, a failed assert in a function whose effects include `panic`) or a result that doesn't fit in 64 bits, and that it stops with exit 72 only where the source reaches `panic("...")`. Running out of heap is the only other stop (exit 71). Where the source stops, every machine path must stop too;
3. for `secret` parameters, proves for runs of any length that no conditional jump, division operand, `rep` count or computed memory address depends on a secret: two runs that agree on public data agree on all of them, and public variables, the heap pointer and the output stay equal at every loop head. At loop heads of proved functions it uses the loop invariants that `yor check` proved;
4. breaks the machine code in small ways and requires the checker to reject the changes (a variant that still passes was proved to behave like the original);
5. assembles with gcc, then reads the ELF file itself, decodes every validated function's bytes with its own x86-64 decoder (`x86decode.py`), and requires them to be exactly the checked instructions, with jumps, calls and rip-relative operands landing on the right labels and symbols; it also reads the memory layout the checker assumes from the file;
6. runs 40 inputs per function and `main` on the CPU, and compares with the interpreter; for a function that may stop early, it also runs up to 3 inputs where the source stops and requires the binary to stop with the same exit code;
7. bounds stack use from the proved depth bound and each function's measured frame.

Calls are matched by position (`# yor-call k` in the assembly) with the source call; the checker proves the arguments equal (arrays by length and elements) and then uses the source call's result. That is sound because a callee computes a function of its arguments, and each callee is validated in turn.

## What is proved, and what is still trusted

- **Machine code:** checked per function for every input and loops of any length (arrays included). It stops early only where the source fails, panics or the heap is full. The x86 instruction model in `x86check.py` is tested by running, not proved. The assembler is not trusted: its output is decoded and compared. Trusted instead: yor's decoder and ELF reader, the runtime print and exit routines, Linux (including that it starts the stack above 2^41 and with the direction flag clear) and the CPU. A machine `int` may stop on 64-bit overflow where the mathematical source would continue, and memory is never reclaimed.
- **Time and memory:** proved in steps (loop iterations plus calls) and stack frames, not CPU cycles. Heap use is bounded only by the arena.
- **Side channels:** no secret-dependent branch, index, division, `rep` count or memory address, in the source and in the machine code. Caches and speculative execution aren't modeled; `imul` is assumed constant time.
- **The tools:** a PROVED verdict rests on the separate checker in `yorcert/` (about 950 lines of Python, standard library only), not on yorc's parser, type checker or verifier. On the examples as they stood when it was written, 203 of the 238 conditions behind PROVED verdicts are closed by a proof that Carcara checks, with 20 rewrite rules taken as axioms; the other 35, mostly integer division and remainder, need Z3 and cvc5 to agree. The checker is not itself verified, and it follows the same verification method as yorc, so a mistake in that method would be in both.
- **Contracts:** a contract can still say something other than what you meant. Mutation and `yor explain` help a person check it.

## Layout

```
yor                launcher script
yorc/lang.py       lexer, parser, AST, type, effect and claim rules
yorc/verify.py     symbolic execution to Z3 obligations; vacuity checks
yorc/interp.py     interpreter with run-time contract checks (closures compiled per node; a tree-walker as reference)
yorc/testing.py    property tests and counterexample replay
yorc/mutate.py     contract-strength mutants
yorc/gates.py      ledger, fresh verifier, done gate
yorc/cache.py      incremental checking: what each piece of evidence depends on, and where it is kept
yorc/watch.py      `yor watch`: re-check on save in a warm process
yorc/effects.py    effect rows: defaults, call rules, summaries
yorc/explain.py    contracts, effects and problems in plain English (text and JSON)
yorc/agentloop.py  `yor next`: check, then explain or done, as one JSON answer with the next edit
yorc/diagnose.py   smallest counterexamples, traces, checked invariant suggestions
yorc/symexec.py    bounded symbolic execution: independent re-check, mutant equivalence
yorc/segsx.py      source side of validation: yor on 64-bit words, one loop-free segment at a time
yorc/compile.py    x86-64 code generator (scalars, arrays, loops, calls)
yorc/x86check.py   translation validation at loop heads, and the machine-level secret check
yorc/x86decode.py  ELF reader and x86-64 decoder: checks the assembler's output
yorc/build.py      build gate: validation, self-test, CPU runs, stack bounds
yorc/certify.py    proof certificates (cvc5 proofs for the separate checker)
yorc/cli.py        command line
yorcert/           the separate checker and its rewrite rules: what a PROVED verdict rests on
tests/             end-to-end tests
bench/             edit-to-verdict timing; agents/: the cross-language agent experiment
skills/yor/        agent skill: how to write yor and act on its verdicts
```
