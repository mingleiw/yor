REQ 1 STATUS: DONE
NOTES:
- Added public `normalize(text: bigint[]): bigint[]` in solution.ts: removes spaces (code 32) from both ends, then one optional `0x`/`0X` prefix; every other value passes through unchanged. It never throws on any text (any length, any 64-bit values).
- `check_request` now calls `normalize`. To keep "no behavior change", it then parses with a new prefix-free parser, `hexDigitBytesOrNull` in hex.ts. Reusing the old `hexBytesOrNull` would strip a second prefix, so "0x0x0a" would have changed from -1 to a match. `hexBytesOrNull` and `parse_hex` keep their old behavior (`hexBytesOrNull` = prefix strip + `hexDigitBytesOrNull`). `withoutHexPrefix` is now exported from hex.ts for `normalize`; neither helper is part of the public API.
- Public signatures are unchanged. `parse_hex` is still the same function object re-exported from hex.ts. `check_header` is untouched and inherits the change through `check_request`.
- The secret-comparison path (`tokens_equal`) is unchanged: constant time, no secret in output. Nothing prints or logs.
- Tests: I added `normalize` cases and double-prefix no-change cases to solution.test.ts. solution.ts compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs`, and all tests pass on node.
- I also ran a throwaway differential check of 200,000 random texts, comparing the new `check_request`/`check_header` with the old logic. Results were identical. I deleted that file and the build output afterwards.
