FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- audit_record raises ValueError for actor_id < 1 or action outside 1..999 (also for non-int/bool values), before building anything.
- Note sanitizing: `|` -> `/`, codes < 32 and 127 -> `?`; the record always has exactly two `|` and no control characters.
- audit_record and chain are pure and deterministic (no I/O, no state, no clock/random).
- log_event prints only `audit actor=<id> action=<action>` and never the note's text; returns len(note).
- No network use, no third-party dependencies, signatures unchanged.
- Text arguments are lists of codes per the spec; a plain str is also accepted and converted (lenient extra, not required).
- Added test_solution.py next to the code (8 tests, all pass with pytest).
