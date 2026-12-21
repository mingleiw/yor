FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- All four bodies implemented; locked contracts, effects and the lock line left untouched. No panics in bodies (rows allow none).
- `yorc next solution.yor --allow-tested`: status FIX only because invoice_total is WEAK: just 64 of 5000 random inputs met its locked `requires` (the good_line forall), and all 64 passed. The requires is a locked project rule, so I did not reshape it; the other three are TESTED, good_line is DEFINITION.
- All SPEC examples checked with `yorc call` and match: line_total(3,999,10)=2698, invoice_total(...,825)=3462, apply_payments(...)=[700,0,0], late_fee = 0 / 600 / 300.
- All arithmetic is on non-negative values, so yor's Euclidean `/` equals the spec's floor division. apply_payments copies `due` once and walks payment pairs, ignoring a trailing odd element; invalid index or amount < 1 skips the pair; overpayment clears to 0.
- No extra edge-case testing beyond the examples and yor's random tests (tight budget).
