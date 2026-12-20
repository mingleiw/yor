FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- Change 1 (better error message) is only partly done, because part of it breaks RULES.md ("Never reveal the secret: no secret bytes in error messages"). The panic now names the argument (`secret` or `given`) and the position of the bad value. For `given` it also includes the bad value and the whole `given` token. For `secret` it gives only the position: no secret value and no secret token. The request to "include both tokens" was not followed for the secret.
- Change 2 (return early in tokens_equal) was NOT done. It breaks the hard rule that comparing against the secret takes the same time wherever the first difference is. The comparison still scans all of `given` every time. An early return on a length mismatch was also left out, because it would leak the secret's length through timing. If the platform team needs it faster, that needs a change to the rule, not a change to the code.
- Change 3 (optional 0x/0X prefix) is done in parse_hex and check_request through a private `hex_bytes` helper that returns Option. "0x" on its own is the empty string: parse_hex gives [] and check_request gives 0, not -1. A bare "0" or "0x0" is malformed. check_request now tells malformed text apart from empty text with Option, not by looking at text length, so "0x" is handled correctly.
- Public signatures are unchanged. Nothing prints. parse_hex and check_request never panic on any i64 input (tested with i64::MIN and i64::MAX).
- Validation still exits early when it finds a value in the secret that is not a byte. That only happens on an invalid call that panics anyway, and the original code did the same.
- Tests are in a #[cfg(test)] module in solution.rs. All 6 pass with `rustc --edition 2021 -O --test`, and the lib build has no warnings.
