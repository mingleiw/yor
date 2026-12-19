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

| Command | What it does |
|---|---|
| `python3 -m yorc check F.yor` | collect evidence for every function, write `F.ledger.json`; exit 1 on any failure |
| `python3 -m yorc explain F.yor --json` | every contract in English, and every problem with the smallest failing input, what running it does, a trace, a next step, and sometimes a checked fix |
| `python3 -m yorc explain F.yor` | the same as text, for people |
| `python3 -m yorc done F.yor` | re-derive everything in a fresh process; prints `DONE` or `NOT DONE` with the blocking reasons |
| `python3 -m yorc run F.yor` | run `main()` with every contract checked at run time |
| `python3 -m yorc test F.yor NAME` | property-test one function (`--fuel N`: steps per run, default 5,000,000) |
| `python3 -m yorc watch F.yor` | re-check on every save, reusing unchanged evidence; fast, but writes no proof certificate |
| `python3 -m yorc build F.yor` | compile a done program to x86-64, check the machine code against the source, run it |

`check` reuses evidence from `.yor-cache/` when nothing it depends on
changed, so re-running it after a small edit is cheap. `done` needs the
proof certificate that a full `check` writes (not `watch` or
`check --no-proofs`), and `build` needs a current `done`. A built binary
exits 70 where the source fails a runtime check, 71 when its heap is full,
and 72 at `panic("...")`.

`explain` uses the ledger from `check` when it is current, and otherwise
runs a quicker check itself. Use `--fn NAME` to focus on one function.

## The loop

1. Write the function with its contract first, then the body.
2. `check`. If every verdict is `PROVED` (or the claim you made), go to 5.
3. `explain --json`. For each problem read `summary`, `input`,
   `what_happens`, `reproduced` and `next_step`; apply `suggested_fix`
   if present (it was verified by re-running the proof before it was offered).
4. Fix the right thing (see "Reading a problem"), then go back to 2.
5. `done`. Fix what it lists under "Blocking". Report what is under
   "For a human to look at" instead of hiding it.

Never weaken a contract just to make a proof pass without saying so, and
never mark something `trusted` to skip a proof you were asked to do.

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
- **Maps and sets:** `{K: V}` and `{K}` with K = int, i64 or bool, V anything.
  `{}` (empty, takes its type from where it is used), `{1: 10, 2: 20}`,
  `{1, 2}`, `k in c`, `m[k]` (needs `k in m`, checked like an array index),
  `m[k] = v;` (insert or overwrite), `add(s, x)`, `remove(c, k)`, `len(c)`.
  They are values like arrays. Quantifiers range over integers, not keys, so
  state facts about the keys you will look up:
  `invariant forall k in 0..len(a): a[k] in m ==> m[a[k]] >= 1`, or for
  two-sum, about `target - a[k]` for the k still to come. A map parameter's
  `len` is only known to be >= 0; maps you build have exact sizes.
- **Not in yor (yet):** iterating over a map's keys, floats, `break`, induction proofs (see
  "Executable specs"). Say what a contract can't state instead of faking it.
  `yor build` compiles only int, i64, bool and `[int]` (strings included),
  without if-expressions, maps or sets, or calls to recursive pure fns at run time; other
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
- If the proof needs induction the prover can't find (e.g. Kadane against a
  max over all ranges), make the function `tested fn` with the same
  `ensures`: every test still checks the result against the reference.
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

- Run `done` and quote its first line (`DONE` / `NOT DONE`).
- Say which functions are `trusted` (assumptions), and any warning under
  "For a human to look at".
- Show the contract in English (`explain --fn NAME`) so a reader can check
  it says what was asked.
