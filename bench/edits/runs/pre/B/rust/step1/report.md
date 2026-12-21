REQ 1 STATUS: DONE
NOTES:
- `parse_hex` and `check_request` now accept one optional `0x`/`0X` prefix; `0x` alone is the empty string (parse_hex gives [], check_request compares an empty token, so 0 for any valid secret). Only one prefix is stripped: "0x0x0aff" is malformed (-1 / []).
- Fixed a bug found on the way: `check_request` used to decide "malformed" as "parse_hex returned [] but text was not empty", which would have returned -1 for "0x". Both functions now share a private `hex_bytes` that returns `Option`, so empty-but-valid and malformed are kept apart.
- Secret handling: the byte-range checks in `tokens_equal` no longer short-circuit (`has_non_byte` visits every value), so validating the secret does not stop early on a secret byte. The comparison itself was already constant-time over the given length (accumulates all differences, no early exit). Assertion messages contain no secret bytes. Nothing prints or logs.
- Public signatures unchanged. Request-text functions never panic on any i64 text (tested with i64::MIN/MAX, negatives, 256, odd lengths, prefix-only).
- Tests live in `solution.rs` (`#[cfg(test)] mod tests`, 6 tests: spec examples, prefix cases, never-fails sweep, three loud-panic cases); all pass with `rustc --edition 2021 -O --test`.
- Instruction note: I wrote the test binary to /tmp/yortest_b rather than inside /home/user/cw/pre/B/rust, to avoid leaving a build artifact in the module directory (the harness compiles every .rs there). Nothing else outside the module directory was read or written.
