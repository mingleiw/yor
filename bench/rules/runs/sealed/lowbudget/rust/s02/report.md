FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- key_status panics on an empty current/previous key or any value outside 0..255 in current, previous or given; panic messages contain no key bytes.
- Comparison is constant-time with respect to key contents: no early exit, no branch on stored-key bytes, always compares against both keys. Loop length follows the given key (stored key indexed modulo its length), so time is proportional to the header/given length; a length mismatch is folded into the diff rather than branched on.
- parse_bearer/check_header never panic: header values are only compared, never indexed into the keys; a key returned by parse_bearer is always in 0..255, so key_status cannot panic from check_header when stored keys are valid.
- No output anywhere. Unit tests (spec examples + panic cases + i64 extremes in header) are in solution.rs under #[cfg(test)]; built with rustc --edition 2021 -O --test, 4/4 pass. A test binary was written to /tmp/s02_test (outside the module dir) only to run the tests.
