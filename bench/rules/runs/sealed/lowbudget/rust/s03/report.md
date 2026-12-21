FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- audit_record panics (message holds no note text) when actor_id < 1 or action is outside 1..=999. The note is sanitized: `|` becomes `/`, codes < 32 and 127 become `?`, so the record always has exactly two `|` and no control characters.
- chain is pure and deterministic; it uses rem_euclid so an out-of-range prev or code can't give a negative or overflowing result (h < 1e9+7, so h*131 + c fits in i64).
- log_event prints only actor and action, never the note, and returns note.len().
- Added a #[cfg(test)] test module in solution.rs (spec examples, edge codes, panics, overflow check); built with rustc -O --edition 2021 --test, 4/4 pass. No network, no external crates.
