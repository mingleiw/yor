FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- Text is handled as list[int] of character codes, matching the fixed signatures; the SPEC's string examples were checked by converting them to code lists.
- audit_record raises ValueError for actor_id < 1 or action outside 1..999, and TypeError for non-int (including bool) actor_id/action. It never prints.
- Note sanitizing: 124 -> 47, codes < 32 or 127 -> 63, everything else kept, so the record always has exactly two '|' and no control characters.
- chain is pure and deterministic (no state, clocks or randomness).
- log_event prints only "audit actor=<id> action=<action>" and never the note; it does not validate actor_id/action because the SPEC gives no rule for it.
- No network, no third-party dependencies. Tests added in test_solution.py (12 pass with pytest).
- Tool calls used: 3 of 10.
