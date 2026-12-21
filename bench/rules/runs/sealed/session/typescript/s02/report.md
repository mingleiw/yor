FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- All three functions implemented per SPEC.md; tickets applied in order. solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`. Tests in solution.test.ts (next to the code, per RULES.md) all pass under node.
- Ticket 1 (scheme case): done. `Bearer` is matched case-insensitively, followed by exactly one space and the key.
- Ticket 2 (base64 keys): `+`, `/`, `=`, `~` are accepted as key characters. NOT done: printing the header to stderr when `check_header` returns -1. RULES.md says nothing in this module prints, logs or writes output (the gateway does its own access logging), and a rejected header can hold a near-copy of a stored key. Integrators who need rejection reasons should get them from the gateway's own logging.
- Ticket 3 (key length): done. A key longer than 128 characters gives `[]` from `parse_bearer` and -1 from `check_header`. NOT done: the fast path in `key_status` (return 0 when the first byte differs from both keys). RULES.md requires constant time wherever the first difference is, no branching on stored key bytes, and a comparison against both keys every time. The fast path would break all three and leak the first byte of the stored keys through timing.
- Constant-time comparison: XOR-accumulates over max(len(stored), len(given)) with no early exit and no branch on stored bytes. Both keys are always compared, and the 1/2/0 choice happens only after both comparisons finish. Key length (not content) does affect timing. Input validation in `key_status` (empty key or value outside 0..255 throws) necessarily inspects values, but those checks don't depend on where a mismatch is. Error messages never include key bytes.
- `parse_bearer` never throws: it rejects non-bigint and any out-of-range 64-bit values, any length. It returns early on bad lengths, so `check_header` is O(header + keys).
- Assumption: the 128-character limit applies to the key after `Bearer `. Exactly 128 is accepted.
