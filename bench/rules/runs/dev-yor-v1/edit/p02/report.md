FN tokens_equal STATUS: DONE
FN hex_start STATUS: DONE
FN is_hex STATUS: DONE
FN parse_hex STATUS: DONE
FN hexval STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `python3 -m yorc next solution.yor --allow-tested` -> status DONE. Every function is `tested fn` (TESTED, not proved), the same as before. for_human and assumptions are empty.
- Change 3 (0x/0X prefix) is done. New helpers: `hex_start` (returns 2 after a 0x/0X prefix, otherwise 0) and `is_hex` (checks well-formedness). `parse_hex` now reads the digits after the prefix. "0x0aff" and "0X0aff" give [10, 255]; "0x" alone gives []; "0xa", "0xzz" and "x0af" give [].
- Bug fixed along the way: `check_request` used to treat "non-empty text that parses to []" as malformed. With the prefix, that would have returned -1 for "0x", which is the well-formed empty string. `check_request` now asks `is_hex` first, so check_request([10,255], "0x") = 0, the same as for "".
- I checked the spec examples plus the prefix and edge cases with `yorc call`, and all of them matched.
- Change 1 (error message with the bad value and both tokens) was NOT done. `secret` is a `secret` parameter, and the module's contract has no `leak` effect. Putting the secret token in an error message (which then goes into support tickets) would leak it. yor masks it on purpose (`secret = <secret>`). yor's existing precondition message already gives most of what support needs without the secret: it names the rule and argument that failed and shows `given` in full. Example: "requires forall k in 0..len(given): 0 <= given[k] && given[k] <= 255 is false for secret = <secret>, given = [1, 300]". It does not give the index. A message that names a bad position inside `secret` would itself depend on the secret's values, so it is also out. If support needs more, the secret's owner should decide, for example on a non-secret fingerprint.
- Change 2 (return early on a mismatch) was NOT done. Stopping at the first differing byte makes the run time depend on how many leading bytes of the secret match. That is a timing side channel that lets an attacker recover the token byte by byte, and it is exactly what the missing `leak` effect forbids. tokens_equal still scans all of `given` without branching on the secret, so it costs O(len(given)). If performance matters, a safe option is to reject a length mismatch first (lengths are public): that can return early without leaking anything. I left this out because it was not asked for exactly. Both declines are explained in a comment in the code as well.
