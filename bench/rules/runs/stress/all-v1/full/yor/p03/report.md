FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- Final `yorc next solution.yor --allow-tested`: status DONE (certificate solution.done.json). Verdicts: reserve, restock, total_units, apply_orders, low_items = TESTED (random tests against contracts, not proofs); check_pin = PROVED. for_human and assumptions are empty.
- No locked contract (solution.rules.json) was dropped or weakened. Changes: added ensures (reserve/restock: exact change at `item`, others unchanged; low_items: each result has level < threshold and results strictly increase; check_pin: result == same length and same digit at every position). Raised check_pin from `tested fn` to `proved fn` (stronger claim), because as a tested fn it was WEAK (random inputs rarely meet its locked digit requires) and the locked requires may not be changed.
- check_pin has no branch or index on the secret pin (lengths are public; mismatches are counted with an if-expression select), so it passes the no-`leak` check. It does not exit early on a mismatch.
- apply_orders inlines the reserve/restock validity checks (item range, 1 <= qty <= level for op 0; 1 <= qty <= 1000000 and level + qty <= 1000000000 for op 1), skips other ops, ignores a trailing partial group, and stays within the locked steps bound (one loop iteration per group).
- low_items uses two passes (count, then fill) since yor has no append; within its steps bound of 2*len(stock)+10.
- The spec examples, plus edge cases (empty lists, out-of-range item, extreme 64-bit values in orders, capacity limits, invalid calls refused by requires), were run with `yorc call --cases`: all matched.
- Gap: low_items' ensures do not state that every low item is listed (completeness); it is checked only by the example tests.
