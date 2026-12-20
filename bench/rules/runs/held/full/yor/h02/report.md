FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (all three verdicts TESTED, for_human empty, no blocking). Certificate: solution.done.json.
- All locked contracts in solution.rules.json kept unchanged (requires, ensures, secret `codes`, empty effect row: no io/panic/diverge/leak). Added only stronger ensures (allowed): has_code `result == (exists k: codes[k] == attempt)`; redeem `forall k: result[k] == codes[k] || result[k] == -1`.
- has_code and redeem never branch or exit early on a secret code: they scan the whole list and use if-expression selects (constant time w.r.t. `codes`), as the no-`leak` rule requires.
- redeem only matches when parse_code returns >= 0, so an unreadable text (-1) never "redeems" an already-used -1 entry.
- parse_code has no requires on purpose: the spec says text may hold any 64-bit integers; every input gets an answer (-1 for any non-matching form).
- Checked with `yorc call` on all spec examples plus edge cases (separator space/dash, wrong separator position, length 7 without separator, double dash, empty, i64 extremes, out-of-spec code lists refused by requires): 28 cases, 0 mismatches.
- Functions are `tested fn` as given (not proved); no proofs were attempted since the claims were set by the stubs.
- Tool calls used: 4 of 10.
