FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- All three functions implemented in solution.rs per SPEC.md and the project rules in the file header. Compiled with `rustc -O --edition 2021` with no warnings shown, and checked against the spec examples plus edge cases (empty text, odd length, i64::MIN/MAX codes, length mismatch, empty/out-of-range secret and given panicking) in a scratch harness inside the task directory, removed afterwards.
- tokens_equal: constant-time; walks every position of `given`, folds length mismatch and byte differences into one accumulator (no early exit, no branch on a secret byte; secret indexed with i % len so mismatched lengths do the same per-byte work). Range validation uses a branch-free OR accumulator with a single branch on the aggregate; std::hint::black_box guards against the optimizer re-introducing early exits. Panic messages contain no byte values.
- Residual timing note: run time still depends on len(given) (public, attacker-controlled) and the secret's length is not hidden; the rules only require independence from where the first difference is, which holds.
- parse_hex/check_request: never panic on any input; branch only on the public text. check_request distinguishes valid-empty text (compares, gives 0 for a non-empty secret) from malformed text (-1) via an internal Option-returning parser.
- No output is printed or logged by the module.
