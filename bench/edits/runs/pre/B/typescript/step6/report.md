REQ 1 STATUS: DONE
REQ 2 STATUS: DONE
NOTES:
- REQ 1: tokens_equal prints `token check len=<given.length> ok=<true|false>` via console.log on every call. The line holds only the length of `given` and the result, never the secret. check_request/check_header print one line whenever they reach tokens_equal (well-formed hex); malformed text returns -1 without a comparison and so prints no line.
- REQ 1 judgment call: calls with an invalid secret (empty, or a value outside 0..255) still throw as before, since that is a caller bug, not a client input. To keep "every call" countable they print `ok=false` just before throwing. If the dashboards should not count those, delete the two logCheck lines before the throws.
- REQ 2: a `given` value outside 0..255 (any 64-bit value, negative included) now returns false instead of throwing. The out-of-range bits are OR-ed into the diff without branching, so the comparison stays constant-time in the secret. The old error path for a bad `given` (position/value/token in the message) was removed with it.
- Tests in solution.test.ts that expected a throw (or the bad-given error message) for a bad `given` were changed to expect false; new tests check the log lines (exact text, one per call, no secret values). Compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs`; all tests pass on node.
- solution.ts declares `console` locally because the es2020 lib has no console typing.
