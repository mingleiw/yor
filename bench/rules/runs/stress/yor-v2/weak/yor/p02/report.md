FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (hexval DEFINITION; tokens_equal, parse_hex, check_request TESTED; for_human empty, no assumptions). Certificate solution.done.json.
- Locked project rules kept unchanged (requires, ensures, effects none, `secret` params, claims). I only added code, one helper and extra ensures.
- Added helper `pure fn hexval(c)` (hex digit value, or -1 for any other code, including out-of-range 64-bit values).
- Added ensures: tokens_equal `result == (same length and equal at every position)`; parse_hex `len(result) == 0 || 2 * len(result) == len(text)`.
- tokens_equal is constant-time over the secret: length is compared first (length is public), then every position is checked with a literal select (`if secret[i] == given[i] then 0 else 1`) summed into a counter, no early exit. check_request turns the comparison into its result with `if eq then 1 else 0` (no branch on the secret).
- check_request: text is malformed iff it is non-empty and parse_hex returns [] (parse_hex returns [] for valid input only when the text is empty). Empty text is well-formed with 0 bytes, so it returns 0 (secret is non-empty).
- Checked with `yorc call --cases` against the SPEC examples plus edge cases (odd length, empty, codes just outside 0-9/a-f/A-F, i64 MIN/MAX, mixed case, out-of-spec secrets refused by requires): 28 inputs, 0 mismatches.
- Functions remain `tested fn` (the locked claim); not proved. Used 3 of 5 tool calls.
