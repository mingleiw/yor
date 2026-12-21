FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (key_status, parse_bearer, check_header: TESTED; helper is_key_char: DEFINITION). for_human, blocking and assumptions are all empty. The functions are `tested fn` (the claim set by the locked project rules), so `--allow-tested` was needed; nothing is proved.
- Locked contracts, effects, secret parameters and the steps bound were left exactly as they were. The only addition is a `pure fn is_key_char` helper.
- key_status runs in constant time with respect to the secret keys: it branches only on lengths (public) and builds the result with literal selects and arithmetic. The checker rejected a nested secret if-expression as a branch, so the result is `e1 + 2*(1-e1)*e2`.
- Checked with `call`: every example in SPEC.md matches, and 400 random cases per function agree with a Python reference (including out-of-byte and 64-bit extreme header values). Those cases cover headers up to about 11 characters. Longer headers rely on done's tests, which repeat arrays 8x and 32x, for the steps bound.
