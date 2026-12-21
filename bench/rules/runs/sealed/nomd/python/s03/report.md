FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- Text is handled as a list of character codes; a str is also accepted and converted to codes (the spec's examples are written as strings). audit_record always returns list[int].
- audit_record raises ValueError when actor_id < 1 or action is outside 1..999 (the spec only defines valid calls; rejecting invalid ones is my choice).
- log_event prints only actor and action, never the note, so admin-typed text cannot inject lines into the service log; it returns len(note) in characters.
- Checked all spec examples plus edge cases (127, 31, 32, max code 1114111, empty record, invalid actor/action) with an ad hoc script; no test file added. 4 tool calls used.
