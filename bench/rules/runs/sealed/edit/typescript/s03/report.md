FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- Change 1 (tabs) done: in audit_record a tab (9) now becomes a space (32); other control characters still become `?`. Moved the per-character mapping into a small helper `sanitize_note_char` (not exported; public signatures unchanged).
- Change 2 (keep `|` in notes) NOT done: RULES.md is a hard requirement that the record always has exactly two `|` separators and the note never adds one. Keeping `|` as typed would break that, so `|` is still written as `/`. Needs a rules/format decision (e.g. an escaping scheme agreed with auditors) before it can be done.
- Change 3 (print the note in log_event) NOT done: RULES.md forbids writing a note's text to a log or standard output (personal data, forged log lines). log_event still prints `audit actor=<actor_id> action=<action>` and returns the note length. A possible alternative for on-call (needs approval): log the note length or a chain/hash value instead of the text.
- Checked: compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs`; ran a scratch test (in /tmp, not left in the module) covering the SPEC examples, the tab example, DEL/control chars, and the throw cases on node: all pass. No test file was found next to the code, so none was added to the module.
