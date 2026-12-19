<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/yor-logo-dark.svg">
    <img alt="yor: a faceted king cobra with a circuit hood and a glowing proof core" src="assets/yor-logo-light.svg" width="720">
  </picture>
</p>

# yor

yor is a small research prototype of a contract-checked language built around one rule: a claim must be backed by evidence. Functions carry `requires` and `ensures` contracts that a machine checks; every claim in the source is a keyword the toolchain must back; every check must have been seen to fail; and nothing is called done until a fresh process re-derives the evidence.

It is a prototype written in Python on top of the Z3 and cvc5 SMT solvers. It has an interpreter and a small x86-64 compiler whose output is checked against the source function by function. See "What is proved, and what is still trusted" below.

## Quick start

```sh
python3 -m pip install z3-solver cvc5   # tested with z3 5.5.0, cvc5 1.5.0, Python 3.13, gcc 13 on x86-64 Linux
python3 -m yorc check examples/loops.yor    # collect evidence, write examples/loops.ledger.json
python3 -m yorc done examples/loops.yor     # re-derive it in a fresh process and gate on it
python3 -m yorc explain examples/loops.yor  # every contract in plain English
python3 -m yorc run examples/loops.yor      # run main() with every contract checked
python3 -m yorc check examples/compiled.yor && python3 -m yorc done examples/compiled.yor
python3 -m yorc build examples/compiled.yor # compile, check the machine code, run it (needs a done certificate)
python3 -m yorc watch examples/loops.yor    # re-check on every save, reusing unchanged evidence
python3 -m unittest discover -s tests       # 53 end-to-end tests, about 60 seconds
```

Run these from the folder that holds `yorc/`. The `yor` script does the same as `python3 -m yorc` once it is executable (`chmod +x yor`).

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

- Types: `int` (mathematical), `i64` (machine; every operation is an overflow obligation), `bool`, `[int]` (arrays with value semantics).
- Contracts are written in the same expression language as code, plus `forall`, `exists`, `==>` and `result`. Contracts are executable, so the same text is proved by Z3 and checked at run time.
- `pure fn` names a definition that contracts can use.
- `io` marks a function that prints. A function without `io` can't call one that has it.
- `bound steps <= e` and `bound depth <= e` bound loop iterations plus calls, and stack frames. `steps` is a ghost counter that invariants can name.
- A `secret` parameter (`k: secret i64`) may not decide a branch, loop, index or division, or be printed.
- Every contract, invariant, assert and measure must be well defined: no division by zero or out-of-bounds read, including inside `pure` functions where they are used.
- Recursion, direct or mutual, needs `decreases` in a proved function.

## Claims are keywords, and claims need evidence

Every function carries one claim. The claim is part of the type system.

| Claim | Evidence yor collects | Verdict |
|---|---|---|
| `fn` (draft) | none required; tests run for information | `DRAFT` |
| `tested fn` | 200 random inputs that meet `requires`, every contract checked at run time | `TESTED`, `WEAK`, `FAILED` |
| `proved fn` | every obligation discharged by Z3, plus the strength checks below, plus tests as an independent second check | `PROVED`, `FAILED`, `UNKNOWN`, `VACUOUS`, `CONFLICT` |
| `trusted "reason" fn` | none; it is an assumption with a mandatory reason, spot-checked by tests | `ASSUMED`, `ASSUMPTION REFUTED` |

A function can't claim more than the functions it calls: a `proved fn` that calls a draft is a compile error. Trusted assumptions propagate: every function lists the trusted functions it rests on.

## Gates

- **Contract strength.** For each proved function, yor checks that `requires` can be met at all (else `VACUOUS`), that `ensures` isn't true for every possible result, and it breaks the body in small ways (flipped comparisons, changed constants, deleted assignments, `return 0`) and checks that the function's own annotations reject each broken version. Each survivor is compared with the original by Z3 and reported as harmless (same behavior) or as a contract gap, with an input where the two differ.
- **Two solvers, two encodings.** Every obligation Z3 proves is re-asked of cvc5. A bounded symbolic executor, written apart from the main verifier, re-checks every proved function with loops unrolled 4 times. Any disagreement is the verdict `CONFLICT`.
- **Counterexamples, replayed.** When Z3 finds a counterexample, yor runs it in the interpreter. "Confirmed by running it" means a real bug. "Not reproduced" means the invariant or a callee's contract is too weak to prove a correct program.
- **Evidence ledger.** `yor check` writes `NAME.ledger.json`: per function, a hash of its text and of the contracts it relies on, the tool versions, every obligation, mutant and test result.
- **Incremental checking.** `yor check` keeps each function's evidence in `.yor-cache/`, under a hash of exactly what that evidence depends on, and reuses it when nothing it depends on changed. Proofs are modular, so they depend on the function's own text, the contracts of what it calls, the pure definitions it uses and its recursion cycle; tests run code, so they also depend on the bodies of everything they reach. Editing a function's body re-proves only that function and re-runs the tests of its callers; moving text or adding a function re-checks nothing else. Line numbers in reused evidence follow the text. A verdict that hit a solver timeout is never reused, and a change to yorc itself, the solvers or the options invalidates everything. Functions that need work are checked in parallel (`--jobs`, default up to 4); `--no-cache` turns reuse off. `yor watch` keeps all of this warm in one process.
- **Fresh verifier.** `yor done` refuses a missing or stale ledger, then runs `check` again in a new Python process with no environment and no shared state, and compares hashes and verdicts. It refuses unless every function is proved (or trusted, or tested with `--allow-tested`), every proved postcondition has been seen to fail on a broken body, and no contract is vacuous or trivial. The fresh verifier never reads or writes the cache, so nothing reused by `check` can reach a certificate. Only then does it write `NAME.done.json`, which lists the assumptions, the warnings, and what is not proved.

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
| `examples/compiled.yor` | a program that passes `done` and `build`: machine code validated, run on the CPU |

`evidence/` holds the output of every command run on these files when this prototype was built.

## The compiler

`yor build` compiles scalar programs (int, i64, bool, loops, calls, recursion, print) to x86-64 Linux assembly and a static binary. It refuses unless the source has a current `done` certificate (`--force` overrides). Then it:

1. checks each function's emitted assembly against the source with Z3 (`x86check.py`): on every input where the source finishes within 4 loop iterations, the machine code returns the same result and prints the same output, or aborts with exit code 70 (64-bit overflow or a division trap), restores rsp and rbp, and writes only inside its own frame;
2. for `secret` parameters, proves that no conditional jump and no division operand depends on a secret, on any path;
3. breaks the machine code in small ways and requires the checker to reject the changes (a variant that still passes was proved to compute the same thing);
4. assembles with gcc, runs 40 inputs per function and `main` on the CPU, and compares with the interpreter;
5. bounds stack use from the proved depth bound and each function's measured frame.

## What is proved, and what is still trusted

- **Machine code:** checked per function for loops up to 4 iterations, not for every input; arrays aren't compiled. The x86 instruction model is tested by running, not proved. The assembler, linker, runtime print routines, Linux and the CPU are trusted. A machine `int` may abort on 64-bit overflow where the mathematical source would continue.
- **Time and memory:** proved in steps (loop iterations plus calls) and stack frames, not CPU cycles. Array memory is bounded only in the interpreter.
- **Side channels:** no secret-dependent branch, index or division, in the source and in the machine code. Caches and speculative execution aren't modeled; `imul` is assumed constant time.
- **The tools:** Z3 and cvc5 must agree, and two independent encodings must agree, but the parser, type checker and Python are trusted, and there is no small proof-checking kernel.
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
yorc/explain.py    contracts in plain English
yorc/symexec.py    bounded symbolic execution: independent re-check, mutant equivalence, source side of validation
yorc/compile.py    x86-64 code generator
yorc/x86check.py   translation validation and machine-level secret check
yorc/build.py      build gate: validation, self-test, CPU runs, stack bounds
yorc/cli.py        command line
tests/             end-to-end tests
bench/             edit-to-verdict timing
```
