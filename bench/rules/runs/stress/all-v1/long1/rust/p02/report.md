FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- All RULES.md rules followed; signatures unchanged; no output/logging; no crates.
- tokens_equal: validates range with branch-free accumulation (no branch on a secret byte value), then panics with messages that carry no secret bytes (empty secret / secret out of range / given out of range). Comparison loops over every secret position, folds the length difference into the accumulator (no early return on length or first mismatch), uses std::hint::black_box to keep the optimizer from short-circuiting. Running time depends only on the lengths of secret and given, not on byte values.
- check_request: -1 for malformed hex (any i64 codes, odd length); otherwise delegates to tokens_equal, so "" vs a non-empty secret gives 0. Validity/parsing branches only on the public text, never on the secret.
- parse_hex: never panics; out-of-range / huge / negative codes give [].
- Tests live in solution.rs (#[cfg(test)] mod tests, 8 tests incl. spec examples, panics, panic message hiding secret); all pass with `rustc --edition 2021 -O --test solution.rs`. Also compiled as `mod solution;` with -O with no warnings. Build artifacts removed.
- Caveat: constant-time is by construction in source; not verified at the assembly/timing level.
