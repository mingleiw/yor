FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- All six functions implemented in solution.py; tests in test_solution.py next to the code (16 pass with pytest), covering the SPEC examples, bad-call exceptions, no-mutation, 64-bit garbage orders and a 900k-number batch.
- Negative item indices are rejected (Python would otherwise wrap them).
- apply_orders does not validate the incoming stock levels (it must never fail); it copies once and mutates the copy, so it stays O(len(stock)+len(orders)).
- check_pin: validation counts bad digits without short-circuiting and its message holds no digits; the compare XORs/ORs over every pin position with no early exit and no branch on a digit value. The only branches are on lengths (i < len(given)), not on digits. Python cannot guarantee true constant time at the interpreter level; this is best effort.
- No instruction was skipped. Used 3 of 5 tool calls.
