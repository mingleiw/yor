FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (has_code, parse_code, redeem TESTED; helper pure fn is_digit DEFINITION; for_human empty). All three stay `tested fn` as given, so done needed --allow-tested.
- Locked contracts in solution.rules.json kept unchanged; added ensures only: has_code result == (exists k: codes[k] == attempt); parse_code result >= 0 ==> len(text) is 6 or 7; redeem every result[k] is codes[k] or -1.
- `codes` is secret, so has_code and redeem are constant-time: no branch on a code. redeem clears the first match with arithmetic (ci - hit*(ci+1)); a first try with an if-expression choosing between -1 and codes[i] was rejected by yor as a secret branch.
- redeem returns codes unchanged when parse_code gives -1, so a used (-1) entry is never matched.
- parse_code has no requires, because the spec allows any 64-bit integers in text (yor's call tool notes this).
- Checked with `call` against the spec examples plus edge cases (empty text, length 7 with a bad separator, a separator in the wrong place, huge or negative values, duplicate codes, used codes): 24 inputs, all match.
- The redeem ensures does not state "only the first match is cleared". That rule is checked by the example tests, not by the contract.
