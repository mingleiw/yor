FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- solution.ts compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts next to the code (per RULES.md); 28 checks, all pass on node 22. The test file itself needs node types for `console`, which are not installed; it was compiled to /tmp with that one type error ignored. solution.ts itself has no errors.
- tokens_equal always walks the whole secret, folds a length mismatch into the diff, and accumulates XOR differences with no early exit and no branch on a secret byte. Range checks use a bitmask OR over all values, with a single branch after the loop, so validation does not branch per secret byte either.
- Thrown messages are fixed strings and never contain secret bytes. Nothing prints or logs.
- check_request: empty text "" is well-formed hex (zero bytes), so it returns 0 (not -1) for a non-empty secret.
- Caveat: JS bigint arithmetic is not guaranteed constant-time at the engine level; the code avoids data-dependent early exits and branches, which is what the rule asks for.
