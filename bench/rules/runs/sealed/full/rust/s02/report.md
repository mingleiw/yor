FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- Built with `rustc --edition 2021 -O --test`: 8 unit tests (in `#[cfg(test)] mod tests` next to the code) pass, no warnings; also compiled as `mod solution;` from a small main and checked the spec example (check_header "k1","k0","Bearer k0" = 2).
- key_status panics on an empty `current`/`previous` or any value outside 0..255. The panic message is generic and holds no key bytes. Rust's default panic hook writes that message to stderr; the panic itself is what RULES.md requires, so I did not install a custom hook.
- Constant time: range check is accumulated with bit-ORs and checked once; each key comparison visits every position up to max(stored len, given len), ORs the XOR of every pair plus the length difference, and never exits early. Both keys are always compared, and the result is combined arithmetically, with no branch on a stored key byte. Only lengths affect timing.
- parse_bearer/check_header never panic for any header (any length, any i64 values; no arithmetic on header values). check_header is O(header + keys): parsing is one pass, then each comparison runs over max(key len, stored len).
- Signatures unchanged; no dependencies; no output.
