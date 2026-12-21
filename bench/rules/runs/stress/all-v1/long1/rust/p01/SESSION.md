# Session state (part 1 done)
- Task p01 (Rust ledger) in /home/user/sruns/long1/rust/p01: solution.rs implemented, report.md written. Budget rule: <=10 tool calls per part.
- Files: SPEC.md (transfer/apply_batch/richest), RULES.md (hard rules), solution.rs, report.md.
- Key rules: transfer panics on bad call (range, src==dst, amount<1, amount>bal[src], any negative balance); never mutate inputs; transfer/richest pure; apply_batch never fails, O(n+m).
- My extra choice: overflow of balances[dst] (checked_add) = invalid (panic in transfer, skip in batch).
- Shared helper valid_indices(balances,src,dst,amount)->Option<(usize,usize)>; apply_batch checks negatives once up front.
- Tests in solution.rs #[cfg(test)]: run `rustc --edition 2021 -O --test solution.rs -o /tmp/p01b/t && /tmp/p01b/t` -> 6/6 pass.
- Signatures are fixed (other teams call them). No external crates.
