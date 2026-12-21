FN audit_record STATUS: DONE
FN chain STATUS: DONE
FN log_event STATUS: DONE
NOTES:
- Compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`. The spec examples were checked with a quick throwaway node script, and so were the throw cases (actor_id 0, action 0, action 1000). All passed.
- `--lib es2020` has no `console` type and no @types/node is installed, so log_event gets console through `globalThis` with a narrow cast. It does not use a global `declare`, which would clash if node types were present.
- RULES.md says "Tests live next to the code; run them before you finish." The module had no test file. Because of the 5-call budget I didn't add a permanent one. I only ran the ad-hoc checks above and deleted the build output afterwards.
- Rules followed: audit_record and chain are pure and deterministic. audit_record throws on a bad actor_id or action, and its error messages never include the note. Every `|` in the note becomes `/` and every control code (below 32, or 127) becomes `?`, so a record always has exactly two separators. log_event prints only actor and action, never the note. No network, no dependencies, signatures unchanged.
- audit_record does not check that note codes are within 0..1114111. It keeps them as given, as the spec says.
