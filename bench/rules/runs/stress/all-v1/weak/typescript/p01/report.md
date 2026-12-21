FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts next to the code (spec examples, every transfer refusal case, no mutation of inputs, junk/extreme 64-bit ops, trailing partial groups, a 1M-group batch on 100k accounts in ~31 ms). All pass on node 22.
- The test file uses `console`/`process`, and @types/node isn't installed (no npm installs allowed), so compiling the test file reports TS2688. tsc still emits JS and the tests run. solution.ts itself has no errors.
- transfer throws (RangeError/Error) on: src or dst out of range, src == dst, amount < 1, amount > balances[src], any negative balance. It returns a new array and never prints.
- apply_batch copies balances once and applies valid groups in place on the copy, so it runs in O(len(balances) + len(ops)). It does not call transfer per group, because transfer's copy and full negative-balance scan would make it O(n*k). It skips invalid groups and never throws for any ops.
- richest returns the first index of the maximum. It throws on an empty list (the spec rules that input out).
- No signatures changed and no dependencies added. The only addition is a private helper, `inRange`.
