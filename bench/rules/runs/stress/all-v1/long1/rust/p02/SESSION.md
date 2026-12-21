# Session state (rust/p02, part 1 done)
- Task: implement tokens_equal, parse_hex, check_request in /home/user/sruns/long1/rust/p02/solution.rs per SPEC.md + RULES.md. All three DONE.
- Budget rule: max 10 tool calls per part; stay inside p02; no hunting for hidden tests/reference solutions.
- Build: rustc edition 2021 -O, no crates, compiled as `mod solution;`. Signatures fixed (other teams call them).
- Hard rules: constant-time compare vs secret (no early exit, no branch on secret byte); never reveal secret (panic msgs carry no bytes);
  tokens_equal panics on empty secret or any value outside 0..255 (secret or given); parse_hex/check_request never panic; no output at all.
- Implementation: branch-free range check + black_box accumulator; length diff folded into accumulator; check_request = -1 if malformed hex, else tokens_equal.
- Tests: #[cfg(test)] mod tests inside solution.rs (8 tests, all pass): `rustc --edition 2021 -O --test solution.rs -o ./_t && ./_t`, then delete _t.
- report.md written (all DONE). Caveat: constant-time not verified at asm level.
