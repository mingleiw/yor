FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`; the tests in solution.test.ts (next to the code: the spec examples, rule cases like throws, huge/negative header values, a 200k-char header) all pass on node.
- key_status throws on an empty current/previous key or any value outside 0..255. The error messages hold no key bytes. The range check is branch-free (v >> 8n accumulated), so it does not branch on stored bytes.
- The comparison is constant-time with respect to byte contents: it always loops over max(len(stored), len(given)), ORs together XOR differences, never exits early, always compares against both keys, and picks the 1/2/0 result arithmetically. Run time depends on lengths, so key length is not hidden (the spec does not ask for that).
- parse_bearer and check_header never throw for any header contents (non-bigint elements are rejected too) and run in linear time. Nothing in the module prints or logs.
- The test file has no console output because `--lib es2020` gives no `console` type. Pass/fail shows as the exit code.
