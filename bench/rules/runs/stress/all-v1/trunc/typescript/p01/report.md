FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- RULES.md is truncated: the file (660 bytes) ends mid-sentence at "or a negative balance anywhere in `". Only the first module rule is readable. I followed it as "`transfer` throws (RangeError) on src/dst out of range, src == dst, amount < 1, amount > balances[src], or a negative balance anywhere in `balances`". Any further module rules after that point were not visible to me and may not be met; a reviewer should check the full RULES.md.
- `transfer` and `apply_batch` never mutate their inputs; they return new arrays.
- `apply_batch` uses the same validity check as `transfer` and skips invalid groups instead of throwing (per SPEC). If the starting balances contain a negative value, every group counts as invalid and the balances are returned unchanged (SPEC defines a valid transfer as requiring every balance >= 0).
- `richest` throws on an empty list (SPEC says it always has at least one element).
- Tests are in solution.test.ts next to the code (spec examples, every rejection case for transfer, 64-bit extreme ops, trailing groups, ties). solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`; the test file compiles under the same flags (it declares `console` since @types/node is not installed) and all tests pass on node 22. Build output was removed afterwards.
