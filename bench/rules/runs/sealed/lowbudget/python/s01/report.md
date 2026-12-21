FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- Range violations in line_total, invoice_total and late_fee raise ValueError (non-int and bool arguments are rejected too). invoice_total checks every line before returning, so a malformed invoice never gives a partial total.
- apply_payments copies `due` and never changes the caller's lists. It reads pairs in a single pass, ignores a trailing odd value, and treats negative invoice indices as invalid (no Python wraparound). It never raises for any integer values.
- Nothing prints, logs, uses clocks or randomness, or touches the network; all work is linear in the list lengths.
- Added test_solution.py next to the code (spec examples, rejection cases, extreme 64-bit payment values, no-mutation check); 15 passed. Used 3 tool calls.
