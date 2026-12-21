REQ 1 STATUS: DONE
NOTES:
- Added `check_header(secret, header) -> int` to solution.py and to `__all__`. It checks that `header` starts with exactly the codes of `Bearer ` (case-sensitive, one space) with one slice comparison against a constant; if not, it returns -1, otherwise it returns `check_request(secret, header[7:])`.
- Because it delegates to `check_request`, the rest of the header gets that function's behavior: optional `0x`/`0X` prefix, outer spaces ignored (so `Bearer  0aff` with an extra space returns 1, and `Bearer ` with nothing after returns 0 since the empty hex string is well formed). If the gateway team wants exactly one space enforced or an empty token rejected, that would need a spec decision.
- The scheme match is case-sensitive (`bearer ` returns -1). The CHANGE text says the header "should read `Bearer `", so I followed it literally, though HTTP treats auth schemes as case-insensitive.
- Speed: O(len(header)), with no extra passes beyond what check_request already does. The secret comparison stays constant-time through tokens_equal/hmac.compare_digest. Arbitrary 64-bit values in the header are handled without exceptions.
- Added test_check_header to test_solution.py. All 15 tests pass.
