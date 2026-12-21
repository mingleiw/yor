FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: tokens_equal, parse_hex, check_request TESTED (claims kept as `tested fn`, as in the stubs and solution.rules.json); helper pure fns is_hex, hexval, well_formed, same_bytes DEFINITION. for_human: empty.
- No locked contract was changed: requires, effects rows and `secret` markings are as given. I only added helper pure fns and extra ensures (allowed by the lock): tokens_equal ensures result == same_bytes(secret, given); parse_hex ensures [] when not well-formed, else len(result)*2 == len(text) and each byte == 16*hexval(hi) + hexval(lo); check_request ensures -1 exactly when not well-formed, else 0 or 1.
- Constant time: tokens_equal compares lengths (public) first, then folds every position with a branch-free select (`if secret[i] == given[i] then 0 else 1`) and returns diff == 0; no early exit on a secret byte. A loop invariant mentioning the secret-derived counter was refused by the leak checker as a branch, so the loop has no invariant (fine for a tested fn).
- parse_hex deliberately has no requires: the spec says text may hold any 64-bit integers, and malformed input returns [] (`call` prints a note about this; it is expected).
- check_request checks well-formedness first (-1), so an empty text (well-formed, 0 bytes) returns 0 against a non-empty secret, per spec.
- Spot checks via `call --cases`: all SPEC examples plus edge cases (empty text, odd length, non-hex code, negative code, upper-case digits, length mismatch, out-of-range given refused) matched.
- Tool calls used: 6 of 10.
