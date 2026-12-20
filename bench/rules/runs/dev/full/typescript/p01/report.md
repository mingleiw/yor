FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`; signatures unchanged; no dependencies.
- transfer throws on src/dst out of range (including negative or huge 64-bit indices), src == dst, amount < 1, amount > balances[src], or any negative balance in the input. It copies the input and never mutates it; no printing.
- apply_batch copies the input once and applies each valid group in place on that copy (O(1) per group), so it runs in O(len(balances) + len(ops)); it never calls transfer per group (that would copy each time and be quadratic) and never throws. Trailing 1-2 numbers are ignored. If the input balances contain a negative value (out of spec), no group can ever be a valid transfer, so it returns an unchanged copy rather than failing.
- richest returns the smallest index of the max as bigint; it throws on an empty list (out of spec: the spec guarantees at least one element).
- Tests are in solution.test.ts next to the code (22 checks: spec examples, every rejection case, non-mutation, wild 64-bit ops, chained groups, a 3M-group batch for speed, tie-breaking). Run: `tsc --strict --target es2020 --lib es2020 --module commonjs solution.test.ts && node solution.test.js`. All pass. The test file declares `console`/`process` itself because @types/node is not installed and no npm installs are allowed.
- Generated .js files (solution.js, solution.test.js) were left in the directory from compiling.
