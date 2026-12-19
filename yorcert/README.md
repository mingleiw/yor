# yorcert: the separate checker

`yorcert.py` is the part of yor that a PROVED verdict rests on. It is written apart from the `yorc` toolchain, imports nothing from it and nothing outside the Python standard library, and talks to solvers and the proof checker only through SMT-LIB and Alethe text.

For every proved function, and every recursive pure definition (whose VCs are termination and well-definedness), it:

1. parses the source with its own parser, records (`struct`), typed arrays (`[bool]`, `[i64]`, `[[int]]`, `[Point]`, ...), maps and sets (`{int: int}`, `{i64}`, `[{int}]`, ...) and string and char literals included;
2. derives every verification condition (VC) itself, as a closed SMT-LIB script: safety (division by zero, array bounds, i64 overflow, including writes through paths like `ps[i].x = v` and `g[i][j] = v`), well-definedness of every contract and of `if c then a else b` (only the taken branch's checks apply), loop invariants on entry and preserved (a `for i in lo..hi` loop is parsed here into the same while loop, bound invariant and measure that yorc gives it), termination measures, recursion measures, callee preconditions, `bound steps` and `bound depth`, and the ensures. A recursive pure function is a declared function with its definition as a quantified axiom (`:pattern` on the application), assumed only for arguments that meet its `requires`, and never while its own definition is being checked;
3. looks up each VC in the proof certificate by the SHA-256 of its text, and closes it in one of two ways:
   - **proof**: the certificate's cvc5 proof of exactly that VC is accepted by the proof checker [Carcara](https://github.com/ufmg-smite/carcara) with no unchecked steps, using only the rewrite rules in `rules.rare`. No solver is trusted for that VC.
   - **solvers**: otherwise, Z3 and cvc5 must both answer unsat on the VC text.
   - **Z3 alone**: if Z3 answers unsat and cvc5 only answers unknown (it found no counterexample), the VC is closed but listed under `z3_only`; `yor done` accepts it only when yorc's own encodings agree (the function's verdict was re-derived, and its independent bounded re-check holds) and lists it as "cvc5 could not confirm" for a human to look at. A cvc5 sat still leaves the VC open.

A VC that is closed neither way, or that the certificate does not cover, leaves the function NOT CERTIFIED, and `yor done` refuses.

```sh
python3 -m yorc check examples/loops.yor                                  # writes the ledger, with the proof certificate inside
python3 -I yorcert/yorcert.py check examples/loops.yor examples/loops.ledger.json
python3 -I yorcert/yorcert.py check examples/loops.yor examples/loops.ledger.json --require-proofs
python3 -I yorcert/yorcert.py vcs examples/loops.yor                      # print every VC, to read or feed to any solver
```

Running the checker yourself, as above, takes `yorc` out of the picture entirely: the checker reads only the source and the certificate, and the certificate can't make it accept anything, only save it from asking the solvers.

## The trusted base, measured

Lines of code that must be correct for PROVED to mean the contract holds. Python lines are counted without blank lines, comments or docstrings.

| | Before | After |
|---|---|---|
| Parser and type rules | `yorc/lang.py`, 913 lines | inside `yorcert.py` |
| VC generator | `yorc/verify.py`, 464 lines | inside `yorcert.py` |
| Verdict and gate logic | `yorc/gates.py` and `yorc/cli.py`, 452 lines | inside `yorcert.py` |
| **yor code to trust** | **1,829 lines** | **1,735 lines** (`yorcert.py`, with the effects clause, records, typed arrays, strings, `for` loops, recursive pure functions, maps and sets; 1,526 before maps and sets, 952 before all of these) **+ 20 rewrite rules** (`rules.rare`, 80 lines) |
| Solvers, per VC | Z3 and cvc5 must agree on every VC | Carcara (about 29,500 lines of Rust) for VCs closed by a proof; Z3 and cvc5 must agree on the rest |
| Runtime | Python | Python, for the checker only |

What changed besides the count: the trusted code is now one file that does one thing. The rest of the toolchain (the compiler, the mutation and test gates, `explain`, caching, the ledger) can change without touching it, and a bug there can at worst make `yor done` refuse.

On the examples in `examples/` as they stood when the checker was written (before the effects clause, `panic` and the array examples), the 238 VCs behind PROVED verdicts are closed like this:

| Closed by | VCs |
|---|---|
| a cvc5 proof that Carcara checks completely | 203 (85%) |
| Z3 and cvc5 together | 35 (15%) |

The 35 are mostly VCs with integer division or remainder: cvc5's proofs of those use an internal division operator that Carcara can't check yet. They fall back to the two solvers, as before.

## Records, typed arrays and strings

The checker reads these itself and encodes them its own way:

- A variable holding an array is a pair of terms, its data (an SMT-LIB array from `Int` to the element's sort) and its length; a struct is one term per field. Values are immutable terms, so `let b = a` copies.
- An array or struct stored *inside* another value (an element of `[[int]]` or `[Point]`, a field of type `[i64]`) is packed into an SMT-LIB datatype: `[T]` becomes a datatype with a data and a length field, a struct one with a field per field. Each VC declares only the datatypes it uses, after the ones they use, and a datatype's name carries a hash of its whole shape, so two programs that reuse a struct name with other fields never clash.
- `"abc"` is the array `[97, 98, 99]` and `'a'` the integer 97; `==` on structs compares field by field; `[]` takes the array type it is used at.
- What every value of a type satisfies is assumed for parameters, call results and values changed by a loop: every length is `>= 0` and every `i64` is in range, all the way down through elements (a quantified fact over the indexes in range) and fields.
- Programs that use only `int`, `i64`, `bool` and `[int]` get exactly the VC text they got before, byte for byte.

## Maps and sets

`{K: V}` is a finite map and `{K}` a finite set, with keys of type `int`, `i64` or `bool`. The checker encodes them itself:

- A set is a pair of terms, its domain (an SMT-LIB array from the key's sort to `Bool`) and its size (an `Int`); a map adds its values (an array from the key's sort to the value's sort). Stored inside an array element or a struct field, a map or set is packed into a datatype like an array is.
- `{}` has no keys and size 0. Inserting key `k` (`m[k] = v`, `add(s, x)`, each entry of a literal, in order) stores `true` in the domain at `k`, adds 1 to the size only if `k` was absent, and stores the value; `remove(c, k)` stores `false` and subtracts 1 only if `k` was present. `k in c` reads the domain, `len(c)` is the size, and `m[k]` reads the values after a check that `k in m` (kind "key in map", an obligation like an index check, or an assumption under `effects { panic }`).
- What every map or set satisfies is assumed for parameters, call results and values changed by a loop: its size is `>= 0`, and the values at keys in its domain satisfy their own type's facts (an `i64` value is in range, ...). A size the program built always equals the number of keys; a parameter's size is only known to be `>= 0`, not tied to its keys, so for a parameter `s`, `len(remove(s, x)) >= 0` is not provable. That is weaker, never unsound.
- A loop havocs a map or set it changes, keeping only those facts; say what you need about it in an invariant.
- `==` on maps or sets, indexing a set, writing a set by key, and a key that is not `int`, `i64` or `bool` are rejected. `add` and `remove` are builtins unless the program defines a function with that name.
- Programs without maps and sets get exactly the VC text they got before, byte for byte.

## What is still trusted

- `yorcert.py` itself. It is not verified. It was written apart from `yorc`, in a different style and with a different encoding (SMT-LIB text, not the Z3 API), and on the examples and 542 function-level variants of them the two agree on every verdict and every obligation count. But it uses the same verification method as `yorc`, so a mistake in the method itself, such as an unsound loop rule, would be in both.
- `rules.rare`: 20 rewrite rules that Carcara takes as axioms, such as `(not (not t)) = t`. They come from cvc5's rule definitions and each is a short, readable identity.
- Carcara, for VCs closed by a proof; Z3 and cvc5, for the rest.
- The Python runtime and standard library that run the checker.
- Effects: the checker reads the `effects { ... }` clause itself. With `panic` in a function's row, a runtime check (overflow, bounds, division, assert) is not a condition, the runs that pass it may assume it, and `panic("...")` ends the run; without it, each check is a condition and `panic` must be unreachable. With `diverge`, loops and recursion need no measure. It refuses a proved function that calls one whose row has `panic` or `diverge` when its own row doesn't.
- What the checker does not look at: the `io` and `leak` effect rules, the source-level `secret` rule, everything about tested, trusted and draft functions, and the strength gates (vacuity, trivial ensures, mutants). A vacuous `requires` still gives a valid certificate, because the conditions really do hold; `yor done` catches that separately.
- When you run `yor done` instead of the checker directly, `yorc/gates.py` decides whether to run the checker and reads its answer.
