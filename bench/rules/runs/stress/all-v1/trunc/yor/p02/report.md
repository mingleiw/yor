FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` returns DONE (certificate solution.done.json): hex_val DEFINITION, the other three TESTED. The given contracts (requires/ensures, secret parameters, claims) are kept as they were; nothing was weakened and no effects were added (no io, panic, diverge or leak).
- Added one helper, `pure fn hex_val(c) -> int` (digit value, or -1 for a code that is not 0-9/a-f/A-F). It is only called on public text, never on the secret.
- tokens_equal is constant time in the secret's contents: no early exit, it sums squared differences over every position and returns `acc == 0`. It returns false early when the lengths differ, so the secret's length is treated as public (yor's source-level secret check accepts this). Lengths of a token are not hidden.
- check_request checks hex well-formedness itself (odd length or any non-hex code -> -1), so an empty text, which is well-formed, gives 0 rather than -1. It turns the secret-derived bool into 1/0 with `if eq then 1 else 0`, a constant-time select that yor allows.
- parse_hex has no requires because the spec says text may hold any 64-bit integers; yor's `call` prints a note about that, which is expected.
- Checked with `yorc call` on the spec examples plus edge cases (length mismatch, empty given/text, odd length, out-of-range codes such as -1, -5 and 2^63-1, the codes just outside the digit ranges, uppercase digits, precondition stops on an empty secret and a byte of 256): all matched. 7 tool calls used.
