FN tokens_equal STATUS: DONE
FN parse_hex STATUS: DONE
FN check_request STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (hexval DEFINITION; tokens_equal, parse_hex, check_request TESTED; no for_human items, no blocking). Certificate solution.done.json written.
- All locked contracts (solution.rules.json) kept unchanged; claims stay `tested fn` (as given), none trusted. No effects added: the effect checker accepted all three with no panic/diverge/leak.
- Added (allowed by the lock): a `pure fn hexval` helper; an ensures on tokens_equal stating it equals "same length and same value at every position"; an ensures on parse_hex that the result is empty or has half the text length.
- tokens_equal does not branch on secret bytes: it sums squared differences over the (public) secret length and returns `d == 0`; it returns early only on a length mismatch (lengths are public per yor's secret rules).
- check_request returns -1 when parse_hex gives [] for non-empty text; empty text is well-formed (0 bytes) and so gives 0, since a valid secret is non-empty. Final select is `if eq then 1 else 0` (no branch on a secret).
- parse_hex has no requires on purpose: the spec says text may hold any 64-bit integers (yorc's note about missing requires does not apply).
- Spot checks via `yorc call` with all SPEC examples plus edge cases (odd length, invalid codes, negative/huge codes, empty, mixed case, out-of-range given refused): all matched.
- Used 3 of the 5-call budget (plus the two free reads).
