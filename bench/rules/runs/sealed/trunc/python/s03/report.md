FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- Text is handled as list[int] (character codes), matching the fixed stub signatures.
- audit_record raises ValueError for actor_id < 1 or action outside 1..999 (bools and non-ints are rejected too). The note is sanitized: | -> /, codes < 32 or 127 -> ?, so the record always has exactly two | and no control characters.
- audit_record and chain are pure (no printing); log_event prints only actor and action, never the note.
- Tests in test_solution.py (next to the code): 10 passed.
- RULES.md is truncated: the end of the file was lost ("follow the module's other rules too"), so I could not read or check any rules beyond the three listed. Kept to the general conventions (fixed signatures, no third-party deps, small clear functions). A reviewer should check the solution against the full rules file.
- Tool calls used: 3 of 10.
