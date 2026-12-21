FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- audit_record does not check the validity range (actor_id >= 1, 1 <= action <= 999); the spec defines no behaviour for invalid calls, so it formats whatever it is given (no panic).
- chain computes in i128 with rem_euclid, so it cannot overflow under `rustc -O` even for out-of-range prev or negative/huge codes; for valid inputs it matches the spec formula exactly.
- log_event prints only actor and action, never the note, so a note containing newlines cannot inject extra log lines; it returns the note's length in characters (codes).
- Checked with a scratch harness in /tmp/s03t (outside the task folder, scratch only): spec examples, control/DEL/pipe mapping, max code point, and chain against the direct formula all pass.
