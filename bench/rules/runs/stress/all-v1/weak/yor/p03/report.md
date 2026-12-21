FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- Final `yorc next solution.yor --allow-tested` status: FIX, but only because check_pin is WEAK. 127 random inputs passed out of 5000 tried. The locked requires (pin and given digits must be 0..9) are rarely met by the random tester. Those requires are locked project rules, so I did not change them. Every other function is TESTED, and the two helper pure fns are DEFINITION.
- No locked contract was changed. I only added ensures and two pure helper fns (sumto, countlow), which the lock allows:
  - reserve and restock: the item changes by exactly qty and every other item stays the same.
  - total_units: the result equals the sum of the levels.
  - low_items: the result is strictly increasing, each listed item is below the threshold, and the count equals the number of such items.
  - check_pin: the result is true exactly when the lengths match and every digit matches.
- check_pin: returns early only on the lengths, which are public. Then it compares every position with no branch on the secret, adding a mismatch count through an if-expression over literals. The checker reported no leak problem.
- apply_orders: changes are applied inline, without calls to reserve or restock, so the steps bound holds (one loop pass per complete group). It uses unbounded int, so any 64-bit order values are safe. Validity is checked against the current levels.
- Spec examples checked with `call`, plus edge cases (empty lists, out-of-range item, op not 0 or 1, extreme 64-bit values, trailing partial group, pin length mismatch). All matched.
- No function is proved; all are `tested fn`, as the stubs declared.
