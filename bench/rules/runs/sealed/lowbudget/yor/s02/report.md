FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` returned status DONE (all three verdicts TESTED, no for_human items, certificate solution.done.json). Spec examples checked with `yorc call`: all match (key_status 1/2/0, parse_bearer "ab-9"/[]/[]/[], check_header 2/-1).
- All three are `tested fn` (the locked claim), so they are random-tested against the contracts, not proved. `--allow-tested` was needed for DONE.
- Locked contracts, lock line and header comment are untouched; only the three stub bodies were replaced.
- key_status compares in constant time with respect to the secret keys (no leak effect): it branches only on public lengths, accumulates squared byte differences over the whole key with no early exit, and turns the result into 0/1 with a literal select, then combines as c + (1 - c) * 2 * p.
- parse_bearer has no `requires` (the spec allows any 64-bit integers in the header); `call` prints a note about that, which is expected.
- check_header's steps bound held in testing (parse is one pass over the header, key_status one pass over each stored key).
