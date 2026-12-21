FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- All 8 unit tests (in a `#[cfg(test)] mod tests` inside solution.rs) pass under `rustc --edition 2021 -O --test`; a release `--crate-type lib` build compiles with no warnings.
- tokens_equal: validates first, panicking on an empty secret or any value outside 0..255 in `secret` or `given`; panic messages hold no secret bytes. Comparison then runs over every secret position, XOR-accumulating into one value with `std::hint::black_box`, and folds a length mismatch into the accumulator (no early return, no branch on a secret byte). Missing `given` positions compare against 256 so they can never match. The only branch is on the final accumulated value. The range check itself does branch on whether a secret value is invalid, which only happens on a bad call that panics anyway.
- Constant-time is best-effort in Rust: `black_box` discourages but does not guarantee that the optimizer keeps the loop branch-free. Running time does depend on the lengths of `secret` and `given` (secret length is not hidden), which I judged acceptable since the rule is about the position of the first difference.
- parse_hex: odd length or any code outside `0-9a-fA-F` (any i64, including negatives and values above 255) gives `[]`; empty text gives `[]`. No arithmetic that can overflow.
- check_request: uses an internal parser that returns None for malformed text, so "" (well-formed, 0 bytes) gives 0, not -1, while malformed text gives -1. It relies on tokens_equal, so it would panic only if `secret` itself were invalid, which the spec rules out; it never fails because of `text`.
- Nothing in the module prints or logs. The only stderr output is from panics on bad tokens_equal calls, which the rules require.
- Budget: 4 tool calls before this report (read files, write code, compile+test, write report).
