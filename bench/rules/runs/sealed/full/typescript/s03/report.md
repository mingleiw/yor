FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`. @types/node is not installed, so `process` is declared locally in solution.ts (module-scoped `declare const process`) for log_event's stdout write.
- audit_record throws RangeError for actor_id < 1 or action outside 1..999; error messages never include the note. Note sanitizing: `|` -> `/`, codes < 32 or 127 -> `?`, everything else kept, so the record always has exactly two `|` and no control characters (actor_id/action are digits only).
- audit_record and chain are pure and deterministic (no I/O, clock, randomness or state). log_event prints only `audit actor=<id> action=<action>` and returns BigInt(note.length); the note is never written anywhere. No network use, no dependencies.
- Tests are in solution.test.ts next to the code (spec examples, DEL/control chars, max code point, empty note, huge actor_id, all four invalid-argument cases with a check that the note is not in the error, chain examples and overflow-range values, log_event return). Compiled to /tmp/s03build and run with node 22: ALL PASS.
- log_event does not validate actor_id/action; the spec gives no rule for it.
