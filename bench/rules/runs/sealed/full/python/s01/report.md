FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- Bad calls raise ValueError (out of range) or TypeError (non-int, including bool) for line_total, invoice_total and late_fee; invoice_total refuses empty lines, length not a multiple of 3, any bad line, or tax_bp outside 0..10000 before billing anything.
- apply_payments copies `due`, never mutates inputs, never raises; negative invoice indices are treated as invalid (no Python wrap-around); trailing single entry ignored. Linear time.
- No printing/logging, no I/O, no state, no third-party deps; signatures unchanged.
- Added test_solution.py next to the code (per RULES); 6 tests pass with pytest, including all SPEC examples.
- Used 3 tool calls of the 10 budget.
