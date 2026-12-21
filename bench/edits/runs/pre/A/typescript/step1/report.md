REQ 1 STATUS: DONE
REQ 2 STATUS: DONE
NOTES:
- REQ 1: added `export function total(balances: bigint[]): bigint` in solution.ts; returns 0n for an empty list, uses bigint so large sums don't overflow, does not modify the input. It moves no money, so the "refuse loudly" rule does not apply to it.
- REQ 2: `richest` now uses `>=` so ties go to the largest index (richest([3, 7, 7]) = 2). Signature unchanged. This changes behaviour for existing callers that relied on the smallest index on ties; SPEC.md still says "smallest such index" and was not edited (outside the change request) - a reviewer may want SPEC.md updated to match.
- transfer and apply_batch are untouched.
- Added solution.test.ts next to the code (per RULES.md): covers the SPEC examples, transfer's refusals and non-mutation, apply_batch with extreme 64-bit values, richest ties, and total (empty, sum, large values, non-mutation). It prints nothing; it throws on failure. Compiled with `tsc --strict --target es2020 --lib es2020 --module commonjs` (no errors, for solution.ts alone and with the test) and passed under node.
