FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- tokens_equal checks the inputs first. It throws an Error with a generic message (no secret bytes) if the secret is empty or any value is outside 0..255. The range check ORs `v & ~0xff` over all values with no branch per value, so checking the secret does not branch on its bytes. The comparison always walks the whole secret and ORs the XOR of each byte plus the length difference, with no early exit. The one branch inside the loop (`i < given.length`) depends only on the public length of `given`. Running time therefore depends on secret.length and not on where the first mismatch is. (BigInt XOR/OR timing in V8 is not formally constant-time, but byte-sized values make it uniform in practice.)
- parse_hex and check_request share a private helper that returns null for malformed text, so check_request can tell "" (valid, 0 bytes, gives 0) apart from malformed text (gives -1). Any bigint value, huge or negative ones included, simply fails the digit range checks. Neither function can throw: check_request only passes bytes in 0..255 to tokens_equal, and a valid secret is guaranteed by the spec.
- Nothing in the module prints or logs.
- Tests are in solution.test.ts next to the code (per RULES.md): 35 checks covering the spec examples, length and position mismatches, bad calls throwing, no secret in the error message, odd, empty, non-hex and 64-bit edge inputs. All pass. Compiled with `tsc --strict --target es2020 --lib es2020 --module commonjs` (no errors) and run on node 22. The test file declares `console` locally because no @types/node is available. Build output was removed afterwards.
- Tool calls used: 5 of 10.
