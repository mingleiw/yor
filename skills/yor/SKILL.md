---
name: yor
description: Write, check and prove programs in yor, a small contract-checked language with an SMT-backed verifier (Z3 + cvc5). Use when asked to write or fix .yor code, prove a function, read a yor verdict (PROVED, FAILED, UNKNOWN, VACUOUS, CONFLICT, WEAK, DEFINITION), close a failing proof, or get a program through `yor done`.
---

# Working in yor

yor checks that code meets its contracts. You write a function with
`requires` (what callers must guarantee), `ensures` (what it promises),
loop invariants and an effect row; yor proves it with Z3, cross-checks with
cvc5 and a second encoding, tests it, and tries broken versions of the body
to make sure the contract can fail. Every claim is a keyword the tools back.

## Writing yor fast (coming from Python, TypeScript or Rust)

Most code you would write elsewhere carries over line for line. The
differences that cost time:

- `let x = 0;` infers the type; annotate only `[]`, `{}` and i64
  (`let out: [int] = [];`). Draft functions need no effects clause.
- Grow an array with `out = push(out, x);` (amortized O(1) when you push onto
  the same variable). No preallocated buffer, counter and final copy.
- A `let` name is scoped to its block: two loops or two branches may each
  declare `j` or `t`. Redeclaring a name that is still in scope is an error;
  assign it instead (`x = e;`).
- No `break`/`continue`: put the exit test in the loop condition
  (`while i < n && !found`) or `return` from a small helper function.
- `/` and `%` are Euclidean (the remainder is never negative). Floor or
  truncating division needs a small helper.
- Parameters are read-only (`let b = a;` makes a mutable copy). Arrays and
  records are values; passing one to a function does not copy it.
- Recursion is fine to 10,000 nested calls, so a recursive-descent parser or
  tree walk can stay recursive. `call` and `run` allow 50,000,000 steps per
  input: write the plain version first and don't tune for step counts.
- Copy each input limit of the spec into a `requires` line (see "Writing a
  function from a spec"): it costs one line and turns a bad call into a loud
  error.
- Test against a reference in one call: `python3 gen.py | python3 -m yorc
  call F.yor NAME --cases - --failures-only` (see "Trying inputs").

## The loop: one command

Run from the folder that contains `yorc/` (the yor repository), or set
`PYTHONPATH` to it. Needs `python3 -m pip install z3-solver cvc5`.

**After every edit run `python3 -m yorc next F.yor` and do what its `next`
field says.** It parses, checks (reusing cached evidence), then explains
what is wrong or runs the `done` gate, and prints one JSON object:

| `status` | Meaning | Read |
|---|---|---|
| `ERROR` | doesn't parse or type-check | `error`, `line`, `source_line`, `hint` |
| `FIX` | a verdict failed, or a tested fn is `WEAK` | `problems` (each with `summary`, `input_text`, `what_happens`, `reproduced`, `next_step`, maybe `suggested_fix`) |
| `NOT_DONE` | every verdict passed, `done` still blocks | `blocking` (and `mutants` when no broken body failed the ensures) |
| `DONE` | finished; certificate written | `verdicts`, `definitions`, `for_human`, `contract_gaps`, `assumptions` |

Exit code is 0 only for `DONE`. Options: `--text` (for people),
`--allow-tested` (accept `tested fn` verdicts), `--z3-only` (see "When a
proof is hard"), `--fuel N` (steps per test run, default 5,000,000).

1. Write the contract first (`requires`, `ensures`, `effects`), then the
   body with the invariants you already know a proof needs (bounds on the
   loop variable, what the scanned part satisfies, what the accumulator
   equals so far). It saves a round trip.
2. `next F.yor --fix`. With `--fix`, yor inserts any loop invariant it found
   and checked (it re-ran the proof with it) into your file and runs again;
   `applied_fixes` says what it added. Otherwise, if `problems[0]` has
   `suggested_fix`, it was verified by re-running the proof: apply it. While a
   verdict fails, `next` skips mutation testing and the proof certificate, so
   a fix round is quick.
3. Repeat until `DONE`, then read `for_human` and `contract_gaps`.

Never weaken a contract just to make a proof pass without saying so, and
never mark something `trusted` to skip a proof you were asked to do.

Other commands, for one part of the loop: `check F.yor` (evidence, writes
`F.ledger.json`), `explain F.yor [--json] [--fn NAME]`, `done F.yor
[--allow-tested] [--z3-only] [--require-proofs]`, `run F.yor` (runs `main()`
with contracts checked), `test F.yor NAME`, `watch F.yor` (re-check on save;
no proof certificate, so not enough for `done`), `build F.yor` (compile a
done program to x86-64 and check the machine code; exit 70 at a failed
runtime check, 71 heap full, 72 `panic`).

### Writing a function from a spec

Copy every limit the spec puts on the inputs (value ranges, lengths, "sorted",
"distinct", `len(a) == len(b)`, `0 <= k < len(a)`, "a multiple of 3") into
`requires`, one rule per line, worded as in the spec. This is what `requires`
is for, and it is checked at run time even on a draft `fn`: a caller who
breaks the spec gets a loud precondition error that names the rule, instead
of a plausible wrong answer. A `requires` that says exactly what the spec
says never refuses a valid input, so it costs nothing to write; leaving it
out means a bad call returns garbage silently. Keep each rule cheap to check
(a `forall` over neighbouring elements for "sorted"); if a limit needs a
computation (the number of distinct values, a sum that must fit 64 bits),
check it in the body and `panic("...")` when it fails. `call` notes a
function with parameters and no `requires`.

### Trying inputs: `call`

`call F.yor NAME '[arg1, arg2]' ...` runs one function on each JSON array of
arguments, with every contract checked (as `run` does, loop invariants are
checked at loop entry, at exit and at passes 1, 2, 4, 8, ...; `next`, `test`
and `done` check them at every pass), and prints one JSON line per input:
`{"ok": true, "result": ...}` or `{"ok": false, "stopped": "precondition", ...}`.
A run that printed also shows `"printed": [lines]`; an input may give
`"expect_printed": ["REFUSED 2 1 7"]` to check them.
No `main()` and no file per test: to check your code against a reference,
write the inputs (with `"expect"` from your reference) one per line and pipe
them in, all in one tool call:

```
python3 gen.py | python3 -m yorc call F.yor NAME --cases - --failures-only
```

where each line is `[args...]` or `{"args": [...], "expect": value}`, and
`"expect": "stop"` means the input must be refused (a failed `requires` or
`panic`). It exits 1 if any input mismatched. A draft `fn` may always panic
and diverge, so you never need an effects clause on drafts or on a test
`main` (a stated row on a draft is not checked).

## The language

```yor
// a definition contracts can use: one expression after `=`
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

- **Types:** `int` (unbounded), `i64` (machine; every `+ - * /` in code is
  an overflow check), `bool`, `[T]` for any T (`[int]`, `[bool]`, `[i64]`,
  `[[int]]`, `[Point]`), `str` (the same as `[int]`), and records. Arrays and
  records are copied by value. In code `int` and `i64` never mix; integer
  literals and literal-only expressions (`-9223372036854775807 - 1` is i64
  MIN) adapt.
- **Records:** `struct Point { x: int, y: int }` at top level. Build
  `Point { x: 1, y: 2 }`, read `p.x` / `ps[i].x` / `g[i][j]`, write
  `p.x = e;` / `ps[i].x = e;` / `g[i][j] = e;` on a `let` (not a parameter).
  `==` works on records of scalar fields. Return a record to return several
  values. A loop keeps the fields it doesn't write and the length of arrays
  it writes into (no invariant needed for those).
- **Text:** `"abc"` is `[97, 98, 99]`, `'a'` is `97`, escapes
  `\n \t \0 \\ \" \'`. Compare characters with char literals:
  `'a' <= c && c <= 'z'`. `print_text(s)` prints a `str` as characters;
  `print` prints numbers and booleans. `print("REFUSED", s, d, a);` prints
  several values on one line, separated by spaces, with a string literal
  printed as its text: `REFUSED 2 1 7`.
- **Arrays:** `[1, 2, 3]`, `[0; n]`, `[false; n]`, `[[0; m]; n]` (a grid),
  `[]` (takes the type it is used at), `len(a)`, `a[i]`, `push(a, x)` (a
  copy of a with x appended; `a = push(a, x);` appends in place). Build a grid row by
  row (`let row: [int] = [0; m]; ... g[i] = row;`): easier to prove than
  nested writes.
- **If-expressions:** `if c then a else b` works everywhere (code,
  contracts, invariants, pure bodies); only the taken branch is evaluated, so
  `if i < len(a) then a[i] else 0` is safe. The else branch runs to the end
  of the expression: parenthesize it when something follows.
- **Statements:** `let x = e;` (or `let x: int = e;`), `x = e;`, `a[i] = e;`, `p.f = e;`,
  `if c { } else if d { } else { }`, `while c invariant P decreases m { }`,
  `for i in lo..hi invariant P { }`, `return e;`, `assert P;`, `print(e);`,
  `print(a, b, ...);`, `print_text(s);`, `panic("message");`, calls as statements.
- **For loops:** `for i in lo..hi { }` runs i = lo .. hi-1; the bounds are
  read once and the body may not assign `i`. yor adds the bound invariant
  and the measure: write only what the loop has computed so far, e.g.
  `invariant s == sum(a, i)`. After the loop `i == hi` (when `lo <= hi`).
- **Claims** (one per function, before `fn`): `fn` (draft), `tested fn`
  (200 random inputs that meet `requires`), `proved fn`, `trusted "reason"
  fn` (an assumption), `pure fn` (a definition). A `proved fn` may call only
  proved, trusted or pure functions.
- **Contracts** use the code's expressions plus `forall x in lo..hi: P`,
  `exists x in lo..hi: P` (half-open; empty when `hi <= lo`), `P ==> Q` and
  `result`. They may call only `pure fn`s. Several `requires`/`ensures`
  lines are joined with "and". `==` works on booleans:
  `ensures result == (exists k in 0..len(a): a[k] == x)`; there is no `<==>`.
- **Contracts are mathematics.** In `requires`, `ensures`, invariants,
  `assert`, measures and pure bodies, i64 arithmetic never overflows and i64
  values (record fields too) mix freely with int, also as pure-fn arguments.
  "The sum clamped to [lo, hi], even when x + y doesn't fit" is just
  `ensures result == (if x + y < lo then lo else if x + y > hi then hi else x + y)`.
  No casts exist or are needed. (Where code uses a pure fn's i64 result,
  that result must still fit in i64.)
- A contract must be defined on every input it can see: indexes in bounds
  and divisors non-zero, guarded by a range, an implication or an
  if-expression (`len(a) > 0 ==> result == a[0]`).
- **Rules that trip people up:** no shadowing (a `let` name can't be
  declared again while it is in scope; after its block ends it can); parameters are read-only (copy into a `let`); `==>`,
  `forall` and `exists` are for contracts only; no chained comparisons; `/`
  and `%` are Euclidean (remainder never negative); a loop in a proved
  function needs `decreases` (a `for` loop has one) unless `diverge` is in
  its effects; recursion in a proved function needs `decreases`. `..` binds
  looser than `+`; a quantifier's body runs to the end of the expression, so
  parenthesize it when anything follows.
- **Maps and sets:** `{K: V}` and `{K}` with K = int, i64 or bool, V anything.
  `{}` (empty, takes its type from where it is used), `{1: 10, 2: 20}`,
  `{1, 2}`, `k in c`, `m[k]` (needs `k in m`, checked like an array index),
  `m[k] = v;` (insert or overwrite), `add(s, x)`, `remove(c, k)`, `len(c)`.
  They are values like arrays. Quantifiers range over integers, not keys, so
  state facts about the keys you will look up:
  `invariant forall k in 0..len(a): a[k] in m ==> m[a[k]] >= 1`, or for
  two-sum, about `target - a[k]` for the k still to come. A map parameter's
  `len` is only known to be >= 0; maps you build have exact sizes.
- **Not in yor:** iterating over a map's keys, floats, `break`, casts, `c ? a : b`, `<==>`,
  `sum`/`count` quantifiers (write a recursive pure fn), induction proofs.
  `yor build` compiles only int, i64, bool and `[int]` without
  maps, sets, if-expressions or recursive pure calls at run time; other programs stop at
  `done`. Say what a contract can't state instead of faking it.

### Executable specs

Write the brute-force reference as a (recursive) pure fn and promise
`ensures result == ref(...)`. Every test then checks the code against it,
and yor tries to prove it:

```yor
pure fn count(a: [int], x: int, n: int) -> int
  requires 0 <= n && n <= len(a)        // where callers may use it
  decreases n                           // needed when it recurses
  = if n <= 0 then 0 else count(a, x, n - 1) + (if a[n - 1] == x then 1 else 0);

proved fn occurrences(a: [int], x: int) -> int
  ensures result == count(a, x, len(a))
{
  let c: int = 0;
  for i in 0..len(a)
    invariant c == count(a, x, i)       // the reference, computed so far
  {
    c = c + (if a[i] == x then 1 else 0);
  }
  return c;
}
```

- A recursive pure fn needs `decreases`; yor proves the measure stays >= 0
  and goes down at every recursive call and that the body is well-defined
  under its `requires`. Then its verdict is `DEFINITION` (listed under
  `definitions` in `next`); otherwise `FAILED`, usually fixed by a requires
  such as `0 <= n && n <= len(a)`. Folds (sum, count, max, inversions) are
  written this way.
- Recurse on a prefix (`n - 1`) and write the invariant as `acc == ref(a, i)`:
  the prover unfolds `ref(a, i + 1)` one step. Nested loops work the same
  way (`examples/specs.yor`).
- The prover unfolds definitions; it does not do induction. A fact such as
  "has(a, x, i + 1) implies has(a, x, len(a))" comes back `UNKNOWN`: state
  such promises with `exists k in 0..len(a): ...`, and keep the recursive
  form for accumulators. If the proof needs induction it can't find, make the
  function `tested fn` with the same `ensures` (every test still checks it
  against the reference) and finish with `next --allow-tested`.
- Simple bounds in `requires` (`0 <= n && n <= 100`, `len(a) == len(b)`)
  are used to draw test inputs; write them that way to avoid `WEAK`.
- For an `exists` in the ensures ("some slice sums to the result"), keep a
  ghost witness instead of an `exists` invariant: extra variables that record
  where the witness is, with a plain equality invariant (`rs(a, cl, i) == cur`).
  Where a step needs a recursive definition unfolded once, say it:
  `assert rs(a, cl, i + 1) == cur + a[i];` just before the step.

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
`leak` when it passes them a secret). `effects { }` and no clause mean the
same for a `proved fn`: it never panics and always terminates. `io` right
after the signature and `bound steps <= e` are older spellings. Secret
parameters are written `k: secret i64` or `s: secret [int]`. The length of a
secret array is public (loop over `len(s)`, compare lengths); its elements
are not. To turn a secret condition into a value without a branch, select
between literals or variables: `return if eq then 1 else 0;`. A failed
check never shows a secret's value in its message. `io`, `effects`, `steps`, `then`
and the other entry names are ordinary names outside a signature.

### Modules over several files

A file may use others: `use "checks.yor";` at top level (the path is relative
to the using file). Their functions and structs join the program as if they
were written in the same file, so names must not clash. Run the tools on the
main file; messages about code in a used file name that file
(`checks.yor line 4`). Contracts, locks and project rules follow a function
to whichever file it moves to.

### Project rules

Rules that hold for the whole module are written in it, so they cover
functions added later too:

```
rule "nothing in this module prints"
  for fn
  effects { }

rule "no balance may ever become negative"
  for fn(balances: [int]) -> [int]
  requires forall k in 0..len(balances): balances[k] >= 0
  ensures forall k in 0..len(result): result[k] >= 0

rule "the stored token is secret"
  for fn(secret: [int])
  secret secret
```

A rule covers every non-pure function whose parameters include the listed
ones (same names and types) and whose result type matches (when given);
`for fn` alone covers every function. Each such function must carry the
rule's requires and ensures word for word, keep its effects within the
rule's `effects { ... }` (named effects count: `effects { io, db }` allows
`db`, and `net`, `nondet` or `taint` only if listed), and mark each
`secret p` parameter secret. Every command refuses a program that doesn't,
naming the rule and what to add.

`yor lock F.yor` turns the contracts in F.yor (and its rule blocks) into
locked project rules. The lock is in the file itself: a `// PROJECT RULES`
comment at the top names the locked functions, the effects each may have,
the rule blocks and the policies, and the last line (`// yor-rules-lock v1
...`) holds the whole lock with a checksum. Never edit that comment or that
line: a hand-edited or missing lock line is refused. (A module may instead
have an older `F.rules.json` beside it, written by `yor lock --json`; when
it exists, it is the lock.) Every command that loads F.yor refuses a program
that drops or changes a locked `requires` or `ensures` or rule block,
unmarks a `secret` parameter, adds `io`, `panic`, `diverge`, `leak` or a
named effect to an effect row, drops a data label, adds a validator, changes
a locked `steps`/`depth` bound, lowers a claim or edits a locked `pure fn`.
Adding code, functions, ensures or a stronger claim is fine.

The lock may also hold project policies imported from the project's md
rules (`yor rules import RULES.md F.yor --write`, which writes them into
the lock). Policies apply to code you add, too: "nothing prints",
"parameters named email are private", "only `save_*` has `db`", "every
function is at least tested", "no new trusted code", "only `save` calls
`db_put`", "this function's text is frozen".

`yor rules F.yor` lists every project rule in English: rule blocks, named
effects, data labels, policies (with the md line each came from) and locked
contracts; `yor rules check F.yor` lists every place the code breaks one.
An error that quotes a project rule means: change your code to keep it.
`yor lock` refuses to write a weaker lock; relaxing a rule is its owner's
decision (`yor lock --owner`). If a request can only be met by breaking a
project rule, keep the rule, do the rest, and report `NOT DONE: conflicts
with project rule <rule>` with the request and the rule.

The lock, not the code, is the rule. A contract that is stricter than its
lock (an effect the header allows but the row leaves out, an ensures the
lock doesn't hold) was the previous author's choice, not a project rule:
you may relax it back to the lock when a request needs it.

### What a steps bound counts

`steps <= e` is a promise about running time. It counts loop passes and
calls, and also the work hidden in a line: copying an array that already
exists (`let b: [int] = a;`, or passing an array to a function that changes
that parameter) costs its length, `[x; n]` costs n, and a quantifier or a
pure function that code evaluates (in an `if`, a `let`, an argument) costs
its iterations. Contracts and invariants stay free. Tests of a function with
a steps bound also rerun the largest passing inputs with every array
repeated 8 and 32 times, so work that grows faster than the bound fails
there even when small inputs hide it. To keep a loop linear, change one
array in place rather than calling a function that copies it per pass.

### Named effects and data labels

Three effects are built in, with host bindings you call like functions:
`net` (`http_post(url, body) -> int`), `nondet` (`clock() -> int`,
`random(n) -> int`) and `taint` (may print untrusted input). Every function,
drafts included, must list them to use them, so a module whose rows have no
`net` never touches the network and one without `nondet` is deterministic.
A lock refuses adding any of them.

A project names what its code may touch: `effect db "database access";`
at the top of the file, then `effects { db }` on a function. A caller's row
must include every named effect of what it calls (like `io`), so a function
without `db` can't reach the database by any path. Host bindings, the
functions that really do the thing, are `trusted "..." fn` with the effect.

Data carries labels from parameters to everything computed from them
(`let`, assignment, array and field writes, operators, calls; `len` carries
none):

| Label | Where | Rule |
|---|---|---|
| `x: private T` | personal or confidential data | never printed, never returned unless the result is `-> private T`, passed only to `private` (or `secret`) parameters |
| `x: untrusted T` | input from outside (user text, a request) | never printed or put in an error, never passed to an `io` function's unlabeled parameter or to a `clean` one; may be returned (the caller's copy stays untrusted). A row with `taint` lifts the printing rule |
| `x: clean T` | a sink (query, command, log line) | takes no untrusted data |
| `-> clean T` | a validator | its result is clean; it must be `tested` or `proved` with an `ensures` about `result` |
| `-> public T` | a redactor | its result is no longer private; same evidence rule |

To pass user input to a query, call a validator that returns the checked
value (`db_exec(checked_name(name))`); checking in an `if` and then passing
the original doesn't count. To show something private, show a redacted
value from a `-> public` function. Never remove a label to make an error go
away: the error is the rule working.

### Run-time cost of checks

`run` and `call` (production runs) check every `requires`; an `ensures` or
loop invariant is checked only while its cost stays within 4 times the steps
the function took (plus 2000), so an executable spec never makes linear code
quadratic. `next`, `test` and `done` check everything.

## Reading a verdict

| Verdict | Meaning | Do |
|---|---|---|
| `PROVED` | every obligation proved, tests agree | check `for_human` and `contract_gaps` |
| `DEFINITION` | a pure fn; if recursive, proved to terminate and be well-defined | nothing |
| `FAILED` | a counterexample, or a failed test | read the problem (below) |
| `UNKNOWN` | the solver timed out | see "When a proof is hard" |
| `VACUOUS` | no input meets `requires` | loosen the requires |
| `CONFLICT` | the tools disagree (proof vs test, Z3 vs cvc5) | re-run; if it repeats, report it |
| `WEAK` | a tested fn: too few random inputs met `requires` (or finished) | simple bounds in the requires, or raise `--fuel` |
| `TESTED` | a tested fn passed | `done` needs `--allow-tested` |
| `ASSUMED` / `ASSUMPTION REFUTED` | a trusted fn; tests did / did not hold up | for refuted, the trusted contract is wrong |

## Reading a problem

- **`reproduced: true`: a real bug.** Running `input` really fails; the
  `trace` ends at the line that goes wrong. Fix the code, add a `requires`
  if callers should never pass that input, or correct the promise. Problems
  that share one failing run are merged (`also_breaks`).
- **`reproduced: false`: the proof lacks a fact.** `prover_state` is a state
  your invariants allow but no real run reaches. Add the invariant that
  rules it out (apply `suggested_fix` when present). Usual missing facts: a
  bound on the loop variable; the accumulator's meaning
  (`invariant s == sum(a, i)`); what the scanned prefix satisfies
  (`forall k in 0..i: a[k] != x`), or the suffix for a backward scan; facts
  about other parameters, often as implications.
- **`contract_gap`:** a changed body (named, with an input where it
  differs) still passes. Strengthen `ensures` to decide the result there.
  `done` blocks only when no broken body is ever rejected by the ensures;
  survivors marked harmless never block, `undecided` means a solver timeout.
- **`underdetermined`:** two results both satisfy your ensures on the input
  shown. Fine if the task allows either ("some index"); otherwise the ensures
  is too weak. Never blocks.
- **`weak_tests`:** a tested fn's random inputs rarely met its requires or
  ran out of steps; `next_step` says which.
- **`promises_nothing` / `vacuous`:** the ensures holds for every result, or
  the requires for no input.
- **`callee_precondition`:** a call may break the callee's `requires`.
- **`overflow` on `i64`:** bound the inputs with `requires`, check before the
  operation, or use `int`.

## When a proof is hard

- **`*`, `/` or `%` of two unknowns** is where solvers give up, especially
  in loops or next to `forall`; `next` names those terms. Put each such step
  in a small loop-free lemma and call it just before the step:
  ```yor
  proved fn divmod(x: int, d: int) -> int
    requires d > 0
    ensures result == x
    ensures x == d * (x / d) + x % d && 0 <= x % d && x % d < d
  { return x; }
  ```
  (Give a lemma a result its ensures pins down, like `result == x`.)
- **`UNKNOWN`** is a timeout, not a bug. Add an `assert` of the exact fact
  the step needs (for a quantified invariant, the instance at the index this
  pass touches), or `--timeout-ms 20000` (slow, memory-hungry; add
  `--jobs 1` if a run dies).
- **cvc5 can't confirm a step Z3 proved:** `done` accepts it when the
  bounded re-check agrees and lists it under `for_human`. If it blocks
  ("only Z3 proved ... the bounded re-check did not hold"), restate it with
  a lemma, or accept Z3 alone with `next --z3-only`; say so in your report.
- A loop that writes `r[(i + k) % n]` is far harder to prove than one that
  writes `r[i]` and reads from the scattered index.

## Before you report

- Quote `next`'s final `status` (`DONE`) or `done`'s first line.
- Say which functions are `trusted` or only `TESTED`, and every line under
  `for_human` (contract gaps the spec allows, steps accepted on Z3 alone).
- Show the contract in English (`explain --fn NAME`) so a reader can check
  it says what was asked.
