FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- audit_record panics when actor_id < 1 or action is outside 1..=999. The panic message names only the bad number, never the note. Note sanitizing: `|` becomes `/`; codes below 32 (any negative out-of-range input too) and 127 become `?`; everything else is kept. So a record always has exactly two `|` and no control characters.
- chain works in i128 with rem_euclid, so it cannot overflow under `rustc -O` (wrapping) and never returns a negative value, even for odd inputs. For valid inputs the result is the same as the spec's formula. It is pure and keeps no state.
- log_event prints only `audit actor=<id> action=<action>` and returns note.len(). The note is never printed.
- No function uses I/O other than log_event's println, no network, no clocks, no randomness, no external crates. Signatures are unchanged.
- Tests: unit tests in a #[cfg(test)] module inside solution.rs (spec examples, sanitizing invariants, panics on bad calls, chain against a naive reference with large values). All 4 pass with `rustc -O --edition 2021 --test`. The test binary was deleted afterward.
- Deviation: my first quick check compiled a scratch harness in /tmp/s03t, which is outside the module directory. I deleted it right after, and the final tests run inside the directory.
