FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- `python3 -m yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: normalize_path TESTED, link_ok TESTED, accept_uploads TESTED, path_char/key_char DEFINITION. for_human and assumptions empty.
- All three are `tested fn` as locked (the lock sets that claim); none is proved. The locked contracts, effects rows (no panic/diverge/leak) and steps bounds are unchanged; I only replaced the bodies.
- Checked with `yorc call --cases` against an independent Python reference: ~400 random inputs per function plus the SPEC examples and edge cases (".", "..", "...", trailing slashes, relative paths; links shorter than "/s/", tokens with extra chars, 64-bit extremes in link and sizes/quota, negative quota). 0 mismatches; out-of-spec inputs (empty path, space char, empty key, non-alphanumeric key) are refused by the requires.
- normalize_path runs in one pass with a buffer and a stack of part starts (linear, within the 8*len(path)+20 steps bound).
- link_ok keeps `key` secret: the only branches are on public data (link contents and len(key)); the per-character comparison is an if-expression selecting 0/1 summed into a mismatch count, with no early exit on the secret.
- accept_uploads uses unbounded int for the running total, so sizes/quota at the 64-bit limits cannot overflow.
- The reference generator was written to /tmp/s04gen (outside the module folder) as scratch input data; nothing else outside the folder was touched.
