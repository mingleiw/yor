FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (key_status, parse_bearer, check_header all TESTED; for_human empty, no assumptions). The locked contracts, the lock comment and the lock line are unchanged; only the three bodies were written.
- All three are `tested fn` (the claim the lock sets), not proved. They pass yor's random tests plus my checks with `call --cases` against a Python reference: 308 key_status inputs (including the spec examples, empty `given`, length mismatches, current == previous) plus 2 out-of-spec inputs that are correctly refused; 415 parse_bearer inputs (spec examples, lowercase "bearer", double space, missing space, values outside 0..255 including 2^63-1 and -2^63, and the characters right next to the allowed ranges such as / : @ [ ` {); 8 check_header inputs (spec examples, empty header, a 507-character header for the steps bound). No mismatches.
- key_status keeps `current` and `previous` secret with no `leak`: it compares lengths only (lengths are public), adds up mismatches with if-expressions that pick between literals, and joins the two outcomes by arithmetic (r1 + 2*r2 - 2*r1*r2). My first version used a nested if-expression for the final pick, and yor refused it as a branch on a secret, so I replaced it.
- parse_bearer has no `requires` because the spec says the header may hold any 64-bit integers; `call` prints a note about that, which is expected here.
- check_header returns -1 when parse_bearer gives [] and otherwise calls key_status; keys from parse_bearer are ASCII, so key_status's 0..255 requires on `given` always holds. The steps bound is checked by the tests (which also rerun larger inputs), not proved.
