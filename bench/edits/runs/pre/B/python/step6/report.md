REQ 1 STATUS: DONE
REQ 2 STATUS: DONE
NOTES:
- tokens_equal now prints `token check len=<len(given)> ok=<true|false>` to stdout on every call that returns a result, including calls made indirectly by check_request and check_header (check_request with malformed hex returns -1 without calling tokens_equal, so nothing is printed then). The line holds only the length of `given` and the result, nothing about the secret.
- Calls with an invalid `secret` (empty, or a value outside 0..255) still raise ValueError, as before, and print no line, because there is no ok value to report. If monitoring wants those counted too, that needs a decision on what to print (I did not invent an ok value for them).
- Out-of-range values in `given` now return false (and log ok=false) instead of raising. The check depends only on `given`, never on the secret; the constant-time compare_digest path is unchanged for in-range input. The unused `_first_bad_position` helper (it built the old error message, which echoed `given`) was removed.
- This is a behaviour change for other teams: callers that caught ValueError for a bad `given` will now get False instead. Updated SPEC.md to describe both changes.
- Tests: removed the two "given out of range raises" cases and the old error-message test, added tests for false-on-out-of-range, the log line format/count (and that no secret bytes appear in it), check_request logging, and no log on a bad secret. 18 tests pass.
