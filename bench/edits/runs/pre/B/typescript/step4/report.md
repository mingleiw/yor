REQ 1 STATUS: DONE
NOTES:
- Added `check_header(secret, header): bigint` to solution.ts (exported, so callers import it from there like the rest). Returns -1n unless `header` starts with exactly the codes of `Bearer ` (capital B, one space); otherwise returns `check_request(secret, rest)`.
- The prefix match is case-sensitive, as CHANGE.md spells it. HTTP (RFC 7235) treats the auth scheme as case-insensitive, so `bearer x` returns -1; if the gateway wants that accepted, it is a one-line change, but CHANGE.md did not ask for it.
- Because the rest goes through check_request unchanged, extra spaces after `Bearer ` and trailing spaces are ignored (`Bearer  0aff ` = 1), and `0x` prefixes are accepted; `Bearer ` with nothing after it returns 0 (same as check_request on empty text). Leading spaces before `Bearer` give -1.
- Speed: a fixed 7-code check with early exit (the prefix is not secret), then one copy of the rest; overall linear in header length. The secret comparison stays in tokens_equal, constant time in the secret. A 200,000-code header test runs fine.
- Not-a-Bearer headers return -1 without validating the secret, matching how check_request treats malformed text.
- Added check_header tests to solution.test.ts (SPEC-style cases, any-64-bit-value fuzz, long header). solution.ts compiles under `tsc --strict --target es2020 --lib es2020 --module commonjs`; all tests pass on node.
