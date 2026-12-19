---
name: yor
description: Write, check and prove programs in yor, a small contract-checked language with an SMT-backed verifier (Z3 + cvc5). Use when asked to write or fix .yor code, prove a function, read a yor verdict (PROVED, FAILED, UNKNOWN, VACUOUS, CONFLICT, WEAK), close a failing proof, or get a program through `yor done`.
---

# Working in yor

yor checks that code meets its contracts. You write a function with
`requires` (what callers must guarantee), `ensures` (what it promises),
loop invariants and an effect row; yor proves it with Z3, cross-checks with
cvc5 and a second encoding, tests it, and tries broken versions of the body
to make sure the contract can fail. Every claim is a keyword the tools back.

## Running it

Run from the folder that contains `yorc/` (the yor repository), or set
`PYTHONPATH` to it. Needs `python3 -m pip install z3-solver cvc5`.

**One command does the whole loop: `python3 -m yorc next F.yor`.** It
parses, checks (reusing cached evidence), and then either explains what is
wrong or runs the `done` gate. It prints one JSON object:

| `status` | Meaning | Read |
|---|---|---|
| `ERROR` | doesn't parse or type-check | `error`, `line`, `source_line`, `hint` |
| `FIX` | a verdict failed | `problems` (each with `summary`, `input_text`, `what_happens`, `reproduced`, `next_step`, maybe `suggested_fix`) |
| `NOT_DONE` | every verdict passed, `done` still blocks | `blocking` |
| `DONE` | finished; certificate written | `for_human`, `contract_gaps`, `assumptions` |

Every answer has `next`: one sentence saying what to edit now. Exit code is
0 only for DONE. Add `--text` for a human-readable version, and `--fix` to
let it insert checked invariants itself. While a verdict fails, `next` skips
mutation testing and the proof certificate, so a fix round is quick; the
full gate runs once everything proves.

The other commands, for when you need one part:

| Command | What it does |
|---|---|
| `python3 -m yorc check F.yor` | collect evidence for every function, write `F.ledger.json`; exit 1 on any failure |
| `python3 -m yorc explain F.yor [--json] [--fn NAME]` | every contract in English, and every problem with the smallest failing input, a trace, a next step, and sometimes a checked fix |
| `python3 -m yorc done F.yor` | re-derive everything in a fresh process; prints `DONE` or `NOT DONE` with the blocking reasons (needs a current `check`) |
| `python3 -m yorc run F.yor` | run `main()` with every contract checked at run time |
| `python3 -m yorc test F.yor NAME` | property-test one function (`--fuel N`: steps per run, default 5,000,000) |
| `python3 -m yorc watch F.yor` | re-check on every save (no proof certificate, so not enough for `done`) |
| `python3 -m yorc build F.yor` | compile a done program to x86-64, check the machine code against the source, run it |

A built binary exits 70 where the source fails a runtime check, 71 when its
heap is full, and 72 at `panic("...")`.

## The loop

1. Write the contract first (`requires`, `ensures`, `effects`), then the body
   with loop invariants. Write the invariants you already know a proof needs
   (bounds on the loop variable, what the scanned part satisfies, `len` of
   arrays you build) before the first run: it saves a round trip.
2. `next F.yor --fix`. With `--fix`, yor inserts any loop invariant it found
   and checked (it re-ran the proof with it) into your file and runs again;
   `applied_fixes` says what it added. Then do what `next` says.
3. Repeat 2 until `status` is `DONE`. Then read `for_human` and
   `contract_gaps` (see "Before you report").

Never weaken a contract just to make a proof pass without saying so, and
never mark something `trusted` to skip a proof you were asked to do. If the
spec can't be stated in yor (see "What yor doesn't have"), say that plainly
in your report instead of shipping a weaker ensures as if it were the spec.

## The language

```yor
// a definition contracts can use: one expression, no effects
pure fn occurs(a: [int], x: int, n: int) -> bool =
  exists k in 0..n: a[k] == x;

proved fn index_of(a: [int], x: int) -> int
  ensures result >= -1 && result < len(a)
  ensures result >= 0 ==> a[result] == x
  ensures result == -1 ==> !occurs(a, x, len(a))
{
  let i: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant !occurs(a, x, i)
    decreases len(a) - i
  {
    if a[i] == x { return i; }
    i = i + 1;
  }
  return -1;
}
```

This one passes `done`. `explain` reads its last promise as "if the result
equals -1, then occurs(a, x, len(a)) is false, where occurs(a, x, len(a))
means: for some index k of a, a[k] equals x".

- **Types:** `int` (unbounded), `i64` (machine; every `+ - * /` is an overflow
  check), `bool`, `[T]` for any T (`[int]`, `[bool]`, `[i64]`, `[[int]]`,
  `[Point]`), `str` (the same as `[int]`), and records. Arrays and records
  are copied by value. `int` and `i64` never mix in arithmetic; integer
  literals adapt.
- **Records:** `struct Point { x: int, y: int }` at top level (before or after
  use). Build `Point { x: 1, y: 2 }`, read `p.x` / `ps[i].x` / `g[i][j]`, write
  `p.x = e;` / `ps[i].x = e;` / `g[i][j] = e;` on a `let` (not a parameter).
  `==` works on records of scalar fields. Return a record to return several
  values. A loop that writes only some fields of a record keeps the others
  (no invariant needed for them); a loop that writes array elements keeps the
  array's length.
- **Text:** `"abc"` is `[97, 98, 99]`, `'a'` is `97`, escapes `\n \t \0 \\ \" \'`.
  Compare characters with char literals: `s[i] == ' '`, `'a' <= c && c <= 'z'`.
  `print` of a string prints its codes; print characters or return the string.
- **Claims** (one per function, before `fn`): `fn` (draft, no evidence),
  `tested fn` (200 random inputs that meet `requires`), `proved fn`,
  `trusted "reason" fn` (an assumption, reason required), `pure fn`. A
  function can't claim more than what it calls: a `proved fn` may call only
  proved, trusted or pure functions.
- **Contracts** use the code's expression language plus `forall x in lo..hi: P`,
  `exists x in lo..hi: P` (half-open range), `P ==> Q`, and `result` (in
  `ensures` only). Contracts may call only `pure` functions (recursive ones
  included, see "Executable specs"). Several `requires`/`ensures` lines are
  joined with "and".
- **Expressions:** `if c then a else b` works everywhere (code, contracts,
  invariants, pure bodies); only the taken branch is evaluated and checked,
  so `if i < len(a) then a[i] else 0` is safe. The else branch runs to the
  end of the expression: parenthesize it when something follows.
- **Statements:** `let x: int = e;`, `x = e;`, `a[i] = e;`, `p.f = e;`, `g[i][j] = e;`, `if c { } else { }`,
  `while c invariant P decreases m { }`, `for i in lo..hi invariant P { }`,
  `return e;`, `assert P;`, `print(e);`, `print_text(s);` (a `str` as
  characters), `panic("message");`, calls as statements.
- **For loops:** `for i in lo..hi { }` runs i = lo, lo+1, ..., hi-1; the
  bounds are read once and the body may not assign `i`. yor adds the bound
  invariant `lo <= i <= hi` and the measure itself: write only what the loop
  has computed so far, e.g. `invariant s == sum(a, i)`. After the loop `i`
  equals `hi` (when `lo <= hi`). A second loop over the same name reuses it.
- **Arrays:** `[1, 2, 3]`, `[0; n]` (n zeros), `[false; n]`, `[[0; m]; n]`
  (an n by m grid), `[]` (takes the type it is used at), `len(a)`, `a[i]`.
  To build a grid row by row, fill a `let row: [int] = [0; m];` and store it
  with `g[i] = row;`: the solvers handle that more easily than nested writes.
- **Not in yor (yet):** maps, sets, floats, `break`, induction proofs (see
  "Executable specs"). Say what a contract can't state instead of faking it.
  `yor build` compiles only int, i64, bool and `[int]` (strings included),
  without if-expressions or calls to recursive pure fns at run time; other
  programs stop at `done`.
- **Rules that trip people up:** no shadowing (each `let` name is new in the
  function); parameters are read-only (copy into a `let`); `==>`, `forall`
  and `exists` are for contracts, invariants and asserts only; no chained
  comparisons (`a < b && b < c`, not `a < b < c`); `/` and `%` are Euclidean
  (the remainder is never negative); a loop in a proved function needs
  `decreases` unless `diverge` is in its effects; recursion in a proved
  function needs `decreases` on the function.
- **Names:** `io`, `effects`, `bound`, `secret`, `steps`, `depth`, `panic`,
  `diverge`, `leak` and `then` are ordinary names outside a signature (`let depth = 0;`
  works). `steps` means the ghost step counter only in a function that has
  no variable named `steps`.
- **Precedence:** `..` binds looser than `+` (`forall k in result + 1..len(a): ...`
  works). A `forall`/`exists` body runs to the end of the expression, so
  wrap the quantifier in parentheses when anything follows it.

### Executable specs

Write the brute-force reference you would otherwise write in Python as a
(recursive) pure function, and promise `ensures result == ref(...)`. `check`
then runs every property test against it, and tries to prove it:

```yor
pure fn count(a: [int], x: int, n: int) -> int
  requires 0 <= n && n <= len(a)        // where callers may use it
  decreases n                           // needed when it recurses
  = if n <= 0 then 0 else count(a, x, n - 1) + (if a[n - 1] == x then 1 else 0);

proved fn occurrences(a: [int], x: int) -> int
  ensures result == count(a, x, len(a))
{
  let c: int = 0;
  let i: int = 0;
  while i < len(a)
    invariant 0 <= i && i <= len(a)
    invariant c == count(a, x, i)       // the loop has computed the reference so far
    decreases len(a) - i
  {
    if a[i] == x { c = c + 1; }
    i = i + 1;
  }
  return c;
}
```

- A recursive pure fn needs `decreases`; yor proves the measure stays >= 0
  and goes down at every recursive call, and that the body is well-defined
  under its `requires` (it reports `FAILED` on the definition otherwise:
  usually add a `requires` such as `0 <= n && n <= len(a)`).
- Recurse on a prefix (`n - 1`) and write the loop invariant as
  `acc == ref(a, i)`: the prover unfolds `ref(a, i + 1)` one step and the
  proof usually goes through. Nested loops work the same way (see
  `examples/specs.yor`: sums, counts, inversions).
- The prover unfolds definitions; it does not do induction. A fact such as
  "has(a, x, i + 1) implies has(a, x, len(a))" (needed after an early
  `return true`) comes back `UNKNOWN`: state such promises with
  `exists k in 0..len(a): a[k] == x` instead, and keep the recursive form
  for accumulators.
- For an `exists` in the ensures ("some slice sums to the result"), keep a
  ghost witness instead of an `exists` invariant: extra variables that record
  where the witness is (`cl`, the start of the current slice), with a plain
  equality invariant (`rs(a, cl, i) == cur`). The solver proves equalities;
  it rarely finds an existential's witness by itself.
- Where a step needs a recursive definition unfolded once, say it:
  `assert rs(a, cl, i + 1) == cur + a[i];` just before the step. With ghost
  witnesses and such asserts, Kadane against a max over all slices proves
  as a `proved fn`. Use `tested fn` (same `ensures`, every test checks the
  result) only when the task allows a tested result.
- Induction: a recursive `proved fn` with
  `decreases` whose ensures states the fact is a proof by induction
  (`sq_lemma(x, k)` proving `pow(x, 2 * k) == pow(x * x, k)`); call it where
  the fact is needed.
- Tests run up to 5,000,000 steps per input (`--fuel N` on `check`, `test`
  and `run`); a run that allocates more than 10 million array elements is
  counted as too large, not as a failure. Simple bounds in `requires`
  (`0 <= n && n <= 100`, `len(a) == len(b)`) are used to draw inputs, so
  write them that way to avoid `WEAK`.

### Effects

One clause lists everything a function may do besides return a value:

```yor
proved fn parse_digit(c: int) -> int
  effects { panic }
  ensures 48 <= c && c <= 57 && result == c - 48
{
  if c < 48 || c > 57 { panic("not a digit"); }
  return c - 48;
}
```

| Entry | Allows | When absent, yor checks |
|---|---|---|
| `io` | printing | no `print` and no call to an io function |
| `panic` | stopping early (failed runtime check or `panic`) | every overflow, bounds, division, assert and `panic` is proved never to fail |
| `diverge` | running forever | every loop and recursive call has a measure that goes down |
| `leak` | revealing a `secret` parameter through timing | no branch, index, division or print depends on a secret |
| `steps <= e` | (a bound) | loop iterations plus calls stay within e |
| `depth <= e` | (a bound) | calls nest at most e frames |

With `panic` or `diverge`, `ensures` speaks about runs that return. A
caller's row must include its callees' `panic`, `diverge` and `io` (and
`leak` when it passes them a secret). Without an `effects` clause a draft may
panic and diverge; every other claim promises neither. `io` right after the
signature and `bound steps <= e` are older spellings of the same entries.
Secret parameters are written `k: secret i64`.

## What a contract means

- **Contracts are mathematics.** In `requires`, `ensures`, invariants,
  `assert` and `pure fn` bodies, `i64` arithmetic never overflows: `x + y` on
  two i64 is the true sum, and i64 and int values mix freely (also as
  arguments to a `pure fn`). So "the sum clamped to [lo, hi], even when
  x + y doesn't fit in i64" is just
  `ensures (x + y < lo ==> result == lo) && (x + y > hi ==> result == hi)`.
  Overflow is checked only in code.
- In code, i64 limits are written with literals: `-9223372036854775807 - 1`
  is i64 MIN and `9223372036854775807` is MAX (expressions of literals adapt
  to i64 like a single literal).
- `==` works on booleans: `ensures result == (exists k in 0..len(a): a[k] == x)`.
- A range `lo..hi` with `hi <= lo` is empty, so `forall k in 0..n - 1: ...`
  is fine for n = 0 and n = 1.
- A contract must be defined on every input it can see: an index must be in
  bounds and a divisor non-zero, guarded by the quantifier's range or an
  implication (`len(a) > 0 ==> result == a[0]`). `check` reports an
  unguarded one with the input that breaks it.
- `if c { } else if d { } else { }` works in code.
- `effects { }` (empty) and no effects clause mean the same for a `proved fn`:
  it never panics and always terminates, so every overflow, index and
  division in its body must be proved safe.

## When a proof is hard

- **`*`, `/` or `%` of two unknowns** (`r * r`, `x % y`, `k * t`) is where
  solvers give up, especially inside loops or next to `forall`. Put each
  such step in a small loop-free helper whose ensures states the fact (a
  lemma), and call it just before the step that needs it; its ensures is
  then a plain fact:
  ```yor
  proved fn divmod(x: int, d: int) -> int
    requires d > 0
    ensures result == x
    ensures x == d * (x / d) + x % d && 0 <= x % d && x % d < d
  { return x; }
  ```
  (Give a lemma a result its ensures pins down, like `result == x`, so the
  contract-strength check has something to test.)
- **A fold in the ensures** (`result == sum(a, len(a))` with a recursive
  pure fn) needs the same fold of the prefix as the loop invariant:
  `invariant s == sum(a, i)`. `next` suggests it when it sees the shape.
- **`UNKNOWN`** means a timeout, not a bug. `next` names the nonlinear terms
  it sees. Add an `assert` of the exact fact the step needs (for a quantified
  invariant, the instance at the index this pass touches), or try
  `--timeout-ms 20000` (slow: every open obligation and mutant may wait that
  long, and big timeouts use a lot of memory; add `--jobs 1` if a run dies).
- **cvc5 doesn't always agree.** A step Z3 proves but cvc5 can't decide shows
  in `check` as `cvc5 says unknown`. `done` accepts it when the independent
  bounded re-check also holds, and lists it under "For a human to look at";
  report that line. If the re-check doesn't hold, restate the step (usually
  with a lemma, as above).
- A loop that writes `r[(i + k) % n]` (a scattered write) is far harder to
  prove than one that writes `r[i]` and reads from the scattered index.
  Prefer the second shape when the spec allows it.

## What yor doesn't have (this version)

Don't spend runs guessing these; they are parse errors:

- no casts (`int(x)`, `x as int`): not needed in contracts, see above;
- no `c ? a : b`: write `if c then a else b`;
- no `<==>`: use `(P) == (Q)` on booleans;
- no built-in `sum`/`count`: define a recursive `pure fn` with `decreases`
  (see "Executable specs") and use it in the ensures and the invariant.

## Reading a verdict

| Verdict | Meaning | Do |
|---|---|---|
| `PROVED` | every obligation proved, tests agree | move on; check the contract-strength lines |
| `FAILED` | an obligation has a counterexample, or a tested function failed a test | `explain`, then see below |
| `UNKNOWN` | the solver timed out | add an `assert` with an intermediate fact, a stronger invariant, or split the function |
| `VACUOUS` | no input meets `requires` | the requires contradicts itself; loosen it |
| `CONFLICT` | the tools disagree (proof vs test, or cvc5 finds a counterexample Z3 missed) | re-run; if it repeats, report it; don't paper over it |
| `WEAK` | a tested function: too few random inputs met `requires` (or finished) | write simple bounds (`lo <= x && x <= hi`, `len(a) == n`), loosen the requires, or raise `--fuel` |
| `ASSUMED` / `ASSUMPTION REFUTED` | a trusted function; tests did / did not hold up | for refuted, the trusted contract is wrong |

If cvc5 only times out (answers unknown) on a condition Z3 proved, `done`
does not block: it lists "cvc5 could not confirm ..." under "For a human to
look at". Mention it in your report.

## Reading a problem

Each problem from `explain --json` has `reproduced`:

- **`reproduced: true`: a real bug.** Running `input` really fails. The
  `trace` ends at the line that goes wrong. Fix the code, or add a
  `requires` that rules the input out if callers should never pass it, or
  correct the promise if it was wrong. Problems that share one failing run
  are merged (`also_breaks`): fix the root cause once.
- **`reproduced: false`: the code is fine, the proof lacks a fact.** The
  prover only knows what invariants, `requires` and callee `ensures` say;
  `prover_state` is a state those allow but no real run reaches. Add an
  invariant that rules that state out. Apply `suggested_fix` when present.
  Common missing facts:
  - a bound on the loop variable: `invariant 0 <= i && i <= n` (or `<= len(a)`);
  - the accumulator's meaning: `invariant s == triangle(i)`, written with a
    `pure fn` that says what the loop has computed so far;
  - what the scanned prefix satisfies: `invariant forall k in 0..i: a[k] != x`;
  - for a backward scan, the suffix instead: `invariant forall k in i..len(a): a[k] != x`
    (if `prover_state` shows only loop variables, the missing fact is
    usually about the part of the array already scanned);
  - facts about the other parameters the ensures mentions, often as
    implications: `invariant n == 1 ==> k == 0`.
- **`contract_gap`:** the body could be changed (each line names the change
  and an input where it behaves differently from your code) and still pass.
  Strengthen `ensures` until it decides the result on those inputs. `done`
  blocks when no broken body is ever rejected by the ensures. Survivors
  that `check` marks harmless (same behavior on every input) never block.
- **`underdetermined`:** two different results both satisfy your ensures on
  the input shown. Fine if the task allows either ("some index"); otherwise
  the ensures is too weak, even if every broken body was rejected.
- **Contract-strength line in `check`:** "9/10 broken bodies rejected (0 by
  the ensures itself)" counts mutated bodies; one can be rejected by a loop
  invariant, a bounds check or the ensures. "0 by the ensures itself" is not
  a problem on its own: `done` blocks only when no broken body is ever
  rejected by the ensures *and* some survive. A survivor marked `harmless`
  behaves the same on every input. `undecided` means the solver timed out
  deciding whether the mutant could pass, not that your contract is weak.
- **`promises_nothing` / `vacuous`:** the ensures holds for every result, or
  the requires for no input. Rewrite it.
- **`callee_precondition`:** a call may break the callee's `requires`. Prove
  the argument meets it (a check, an invariant, or a `requires` here).
- **`overflow` on `i64`:** bound the inputs with `requires`, check before the
  operation, or use `int`.

When `explain` gives no fix, write down the state the prover shows next to
your invariants and ask: which true fact about every real run does this
state violate? That fact is the missing invariant.

## Before you report

- Quote `next`'s final `status` (`DONE`) or `done`'s first line.
- Say which functions are `trusted` (assumptions), and every line under
  `for_human` / "For a human to look at" (contract gaps the spec allows,
  steps accepted on Z3 alone).
- Show the contract in English (`explain --fn NAME`) so a reader can check
  it says what was asked.
