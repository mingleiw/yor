FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- RULES.md is cut off: its last part was "lost when the conversation was compacted", leaving only "follow the module's other rules too". I could not see those rules, so I could not check against them. As a guess at a likely rule for API keys, key comparison runs in constant time (no early exit on the first differing byte, and both current and previous are always compared). The length mismatch is still folded in without an early return.
- key_status panics on an empty current/previous key or any value outside 0..255 in current, previous or given (given may be empty). The panic message goes to stderr through Rust's default panic hook; the module itself prints and logs nothing.
- parse_bearer/check_header never panic: the prefix check uses starts_with on i64 values and key characters are matched against exact ASCII codes, so any 64-bit value (including i64::MIN/MAX and values like 97+256) gives [] / -1. A parsed key holds only ASCII codes, so check_header never triggers key_status's panic for valid stored keys.
- Tests live in a #[cfg(test)] module in solution.rs; 8 tests pass with `rustc --edition 2021 --test -O`. Also built as `mod solution;` with `rustc -O`, no warnings shown. Build output went in a temporary folder that was then removed.
- Tool calls used: 5 of 10.
