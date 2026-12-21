FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- Change 1 (tabs) done: in audit_record a tab (9) becomes a space (32); every other control character still becomes `?`. audit_record(15, 7, "a<tab>b") = "15|7|a b". The mapping is now in a small helper, sanitized_note_char.
- Change 2 (keep `|` in notes) NOT done on purpose: RULES.md says the record always has exactly two `|` separators and the note never adds one. Keeping `|` as typed would let a note forge extra fields. `|` still becomes `/`. Compliance and the module owners need to agree on another way, for example an escape sequence that can be undone, which would change the record format.
- Change 3 (print the note in log_event) NOT done on purpose: RULES.md says a note's text must never go to a log or standard output, because notes may hold personal data and forged log lines. log_event still prints `audit actor=<id> action=<action>` and returns the note length. On-call could get the note from the audit record (which is sanitized) instead of the service log.
- chain is unchanged and does not overflow: h < 1000000007, so h*131 + c stays far inside i64.
- Added #[cfg(test)] tests next to the code (spec examples, tab, control chars, bad-call panics, chain bound). Built with `rustc -O --edition 2021 --test`: 5 passed. Also built as `mod solution;` in a scratch main (since deleted): only dead-code warnings for unused functions. Public signatures are unchanged. File formatted with rustfmt.
