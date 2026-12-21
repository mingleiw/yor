FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- Added test_solution.py next to the code (RULES: tests live next to the code); 9 tests pass with pytest, covering the SPEC examples, every refusal in RULES, no mutation, no output, huge/negative 64-bit order values and a 1.2M-entry batch.
- Negative item numbers are refused (reserve/restock) or skipped (apply_orders), since Python would otherwise accept them as indexes from the end.
- apply_orders copies stock once and updates the copy in place, so it is O(len(stock) + len(orders)); it does not re-validate the incoming stock levels (the spec assumes a valid stock list, and it must never fail).
- check_pin range-checks all digits with a branch-free accumulator, then raises one generic message with no digits in it. A length mismatch returns false without comparing digits (length is not a PIN digit); equal-length inputs are compared over every position with XOR/OR and no early exit. Python cannot guarantee true constant time at the machine level.
- Error types: IndexError for item out of range, ValueError for everything else.
