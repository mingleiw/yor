FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- tokens_equal: loops over the whole secret every time and ORs `secret[i] ^ given[i]` into one accumulator; a length mismatch is folded into the same accumulator, so there is no early exit and no branch on a secret byte. The only branch inside the loop is on the public length of `given`. Range validation is also branch-free per byte (ORs `v & !0xff` over all values) with a single panic at the end.
- tokens_equal panics on an empty secret or any value outside 0..255 in secret or given (including values of `given` past the secret's length). Panic messages contain no secret bytes. Note that Rust's default panic hook writes the message to stderr; that is the "refuse loudly" the rules require, and the module itself never prints.
- parse_hex / check_request never panic on any input: odd length or any non-hex code (any i64, including values like 48 + 2^32) gives [] / -1. Empty text is well-formed: parse_hex gives [], check_request gives 0 (secret is non-empty). check_request decodes once via a private helper so it can tell "malformed" from "empty", then compares with tokens_equal. Hex decoding itself is data-dependent, but it runs on the request text, not the secret.
- No arithmetic can overflow (largest value computed is 15*16+15).
- Unit tests are in solution.rs (#[cfg(test)] mod tests, 7 tests, all pass with `rustc --edition 2021 -O --test`). Also checked it compiles as `mod solution;` from a main.rs.
- Deviation: build/test binaries were written to /tmp/p02test (scratch copies of solution.rs and a tiny main.rs), not inside the module folder, to keep the folder clean. Nothing else outside the folder was read or touched.
