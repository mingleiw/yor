REQ 1 STATUS: DONE
NOTES:
- Moved `parse_hex` and its helpers (`hexval`, `withoutHexPrefix`, `hexBytesOrNull`) unchanged into new `hex.ts`. `solution.ts` re-exports `parse_hex` (same function object), so callers still import everything from `solution`.
- `hexBytesOrNull` is exported from `hex.ts` because `check_request` (still in `solution.ts`) needs it to tell "" / "0x" (-> 0 or 1) from malformed text (-> -1). It is not re-exported from `solution.ts`, so the public API is unchanged.
- No behavior change: `tokens_equal`, `check_request` and the parsing code are byte-for-byte the same logic. Constant-time comparison, loud refusal of bad `tokens_equal` calls, never-fail parsing and no-output rules still hold.
- Added two assertions to `solution.test.ts` (solution's `parse_hex` is hex.ts's; hex.ts parses directly). `solution.ts` compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs` with no errors; all tests pass on node.
