FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- Constant-time rule (RULES.md): tokens_equal always walks the full secret, ORs `s ^ g` into an accumulator (length difference folded in too), and only checks the accumulator at the end. No early exit, no branch on a secret byte. Positions missing from `given` compare against -1, which differs from every valid byte. The loop runs secret.len() times, so timing reveals the secret's length but not where the first difference is.
- check_request uses a private helper (hex_bytes) that tells "malformed" (-1) apart from "well-formed but empty" (empty text gives 0 for any non-empty secret). parse_hex returns [] for both cases, as the spec says. Branching in parsing only depends on the request text, never on the secret.
- Hex digits are matched on exact i64 ranges, so any 64-bit value (negative, >255, codes 256 apart from digits) is rejected without casting or overflow.
- Public signatures unchanged. Unit tests are in a #[cfg(test)] module in solution.rs (spec examples plus edge cases); all 3 tests pass with `rustc -O --edition 2021 --test`. The only warnings are "never used" from the empty test harness main.
- Instruction deviation: to compile the module I copied solution.rs into a scratch dir /tmp/p02t (with a one-line main.rs doing `mod solution;`) rather than adding build files to the module directory. Nothing outside p02 was read.
