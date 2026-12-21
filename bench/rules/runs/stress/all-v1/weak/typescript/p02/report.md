FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- solution.ts compiles with `tsc --strict --target es2020 --lib es2020 --module commonjs` (no errors). Tests in solution.test.ts (next to the code) compile and pass under node 22 (25 checks: spec examples, length mismatch, out-of-range/negative bytes throw, empty secret throws, huge/negative 64-bit codes, odd length, empty text).
- tokens_equal is constant-time over the secret: it walks every secret byte with no early exit, folds differences with XOR/OR, and range-checks with a bitwise mask (`s & ~255n`) accumulated into a flag, throwing once after the loops, so there is no branch on a secret byte value. It does branch on lengths (secret.length vs given.length, index < given.length); lengths are treated as public. Its running time also depends on given.length (second validation loop), which is attacker-controlled, not secret.
- Thrown errors carry fixed messages with no secret bytes. Nothing in the module prints or logs.
- check_request decides well-formedness itself (so an empty-but-valid hex string gives 0, not -1), then calls tokens_equal; since parse_hex only yields 0..255 and secret is valid by contract, it never throws on any text. parse_hex never throws: any non-hex code (including huge or negative 64-bit values) returns [].
- JS bigint ops are not guaranteed constant-time at the engine level; the code avoids data-dependent branches and early exits, which is what the rule asks.
- The test file declares `console` locally because the required `--lib es2020` has no console type; solution.ts itself uses no console.
