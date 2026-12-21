FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- RULES.md is truncated: the end of the file was lost ("follow the module's other rules too"), so only the visible rules could be checked. Visible rules followed: audit_record throws a RangeError for actor_id < 1 or action outside 1..999; audit_record and chain are pure (no output); the note is sanitized ('|' -> '/', codes < 32 and 127 -> '?'), so a record always has exactly two '|' and no control characters. Signatures unchanged; no dependencies.
- log_event prints only `audit actor=<id> action=<action>` (the note is never logged) and returns the note's length as bigint. It does not validate actor_id/action, since the spec gives no validity rule for it.
- chain does not validate `prev`; the spec states the caller's range (0 <= prev < 1000000007) but no rule asks for a throw.
- lib es2020 has no `console` type and @types/node is not installed (no npm installs allowed), so both files carry `declare const console: { log(...args: unknown[]): void };`. solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests live next to the code in solution.test.ts (16 checks: spec examples, bounds, sanitizing incl. DEL/NUL/max code point, two-pipe/no-control invariants, chain modulo, log_event). All pass under node 22 (compiled to a temp dir inside the module folder, then removed).
