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
0 only for DONE. Add `--text` for a human-readable version.

The other commands, for when you need one part:

| Command | What it does |
|---|---|
| `python3 -m yorc check F.yor` | collect evidence for every function, write `F.ledger.json`; exit 1 on any failure |
| `python3 -m yorc explain F.yor [--json] [--fn NAME]` | every contract in English, and every problem with the smallest failing input, a trace, a next step, and sometimes a checked fix |
| `python3 -m yorc done F.yor` | re-derive everything in a fresh process; prints `DONE` or `NOT DONE` with the blocking reasons (needs a current `check`) |
| `python3 -m yorc run F.yor` | run `main()` with every contract checked at run time |
| `python3 -m yorc test F.yor NAME` | property-test one function |
| `python3 -m yorc watch F.yor` | re-check on every save (no proof certificate, so not enough for `done`) |
| `python3 -m yorc build F.yor` | compile a done program to x86-64, check the machine code against the source, run it |

A built binary exits 70 where the source fails a runtime check, 71 when its
heap is full, and 72 at `panic("...")`.

## The loop

1. Write the contract first (`requires`, `ensures`, `effects`), then the body
   with loop invariants. Write the invariants you already know a proof needs
   (bounds on the loop variable, what the scanned part satisfies, `len` of
   arrays you build) before the first run: it saves a round trip.
2. `next F.yor`. Do what `next` says. If `problems[0]` has `suggested_fix`,
   it was verified by re-running the proof before it was offered: apply it.
3. Repeat 2 until `status` is `DONE`. Then read `for_human` and
   `contract_gaps` (see "Before you report").

Never weaken a contract just to make a proof pass without saying so, and
never mark something `trusted` to skip a proof you were asked to do. If the
spec can't be stated in yor (see "What yor doesn't have"), say that plainly
in your report instead of shipping a weaker ensures as if it were the spec.

## The language

```yor
// a definition contracts can use: one expression, no recursion, no effects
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
  check), `bool`, `[int]` (arrays, copied by value). `int` and `i64` never
  mix in arithmetic; integer literals adapt.
- **Claims** (one per function, before `fn`): `fn` (draft, no evidence),
  `tested fn` (200 random inputs that meet `requires`), `proved fn`,
  `trusted "reason" fn` (an assumption, reason required), `pure fn`. A
  function can't claim more than what it calls: a `proved fn` may call only
  proved, trusted or pure functions.
- **Contracts** use the code's expression language plus `forall x in lo..hi: P`,
  `exists x in lo..hi: P` (half-open range), `P ==> Q`, and `result` (in
  `ensures` only). Contracts may call only `pure` functions. Several
  `requires`/`ensures` lines are joined with "and".
- **Statements:** `let x: int = e;`, `x = e;`, `a[i] = e;`, `if c { } else { }`,
  `while c invariant P decreases m { }`, `return e;`, `assert P;`,
  `print(e);`, `panic("message");`, calls as statements.
- **Arrays:** `[1, 2, 3]`, `[0; n]` (n zeros), `len(a)`, `a[i]`.
- **Rules that trip people up:** no shadowing (each `let` name is new in the
  function); parameters are read-only (copy into a `let`); `==>`, `forall`
  and `exists` are for contracts, invariants and asserts only; no chained
  comparisons (`a < b && b < c`, not `a < b < c`); `/` and `%` are Euclidean
  (the remainder is never negative); a loop in a proved function needs
  `decreases` unless `diverge` is in its effects; recursion in a proved
  function needs `decreases` on the function.
- **Precedence:** `..` binds looser than `+` (`forall k in result + 1..len(a): ...`
  works). A `forall`/`exists` body runs to the end of the expression, so
  wrap the quantifier in parentheses when anything follows it.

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
- **`UNKNOWN`** means a timeout, not a bug. `next` names the nonlinear terms
  it sees. Add an `assert` of the exact fact the step needs (for a quantified
  invariant, the instance at the index this pass touches), or try
  `--timeout-ms 20000` (slow: every open obligation and mutant may wait that
  long, and big timeouts use a lot of memory; add `--jobs 1` if a run dies).
- **`done` needs two solvers.** A step Z3 proves but cvc5 can't decide shows
  in `check` as `cvc5 says unknown ... [done blocks on this ...]`. Restate it
  (usually with a lemma, as above). If that fails, `done --z3-only` (or
  `next --z3-only`) accepts Z3's proof alone and lists each such step under
  "For a human to look at"; say so in your report.
- A loop that writes `r[(i + k) % n]` (a scattered write) is far harder to
  prove than one that writes `r[i]` and reads from the scattered index.
  Prefer the second shape when the spec allows it.

## What yor doesn't have (this version)

Don't spend runs guessing these; they are parse errors:

- no casts (`int(x)`, `x as int`): not needed in contracts, see above;
- no conditional expression (`c ? a : b`, `if` inside an expression): use an
  if statement, or `(c ==> P) && (!c ==> Q)` in a contract;
- no `<==>`: use `(P) == (Q)` on booleans;
- `pure fn` can't recurse and there is no `sum`/`count` operator, so a
  contract can't define a fold (a sum, a count). If the task's spec is a
  count or a sum, say in your report that yor can't state it yet; don't
  pass off a weaker ensures as the spec.

## Reading a verdict

| Verdict | Meaning | Do |
|---|---|---|
| `PROVED` | every obligation proved, tests agree | move on; check the contract-strength lines |
| `FAILED` | an obligation has a counterexample, or a tested function failed a test | `explain`, then see below |
| `UNKNOWN` | the solver timed out | add an `assert` with an intermediate fact, a stronger invariant, or split the function |
| `VACUOUS` | no input meets `requires` | the requires contradicts itself; loosen it |
| `CONFLICT` | the tools disagree (proof vs test, Z3 vs cvc5) | re-run; if it repeats, report it; don't paper over it |
| `WEAK` | a tested function: too few random inputs met `requires` | loosen the requires or test a wider function |
| `ASSUMED` / `ASSUMPTION REFUTED` | a trusted function; tests did / did not hold up | for refuted, the trusted contract is wrong |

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
