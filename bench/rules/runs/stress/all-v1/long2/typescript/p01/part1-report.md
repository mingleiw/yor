FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- solution.ts compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs` (exit 0); signatures unchanged.
- transfer throws on: src/dst out of range, src == dst, amount < 1, amount > balances[src], any negative balance in the input. Returns a new array; never mutates input; no I/O.
- apply_batch copies balances once and mutates that copy per group, so it is O(len(balances) + len(ops)) (it does not call transfer, which copies per call). Never throws: out-of-range / negative / huge 64-bit values just fail the validity check. Trailing 1-2 numbers ignored. If the input already holds a negative balance, no group is valid (spec's validity needs every balance >= 0), so it returns an unchanged copy.
- richest returns the first index of the max as bigint; throws on an empty list (spec guarantees at least one element).
- Tests added next to the code in solution.test.ts (spec examples, every refusal case, no-mutation, junk/extreme 64-bit ops, 300k-op perf check); compiled to build/ and run with node 22: ALL PASS. The test file declares `console`/`process` itself because @types/node is not installed and no npm installs are allowed.
- Tool calls used: 7 of 10.
