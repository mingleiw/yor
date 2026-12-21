FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- Change 1 (small-order shipping) implemented in `invoice_total`: adds a flat, untaxed 499 cents when the subtotal (sum of line totals, before tax) is below 5000; tax is still computed on the subtotal. Constants `SMALL_ORDER_THRESHOLD_CENTS` / `SMALL_ORDER_SHIPPING_CENTS` added at module top. Note this changes the SPEC example: invoice_total([3, 999, 10, 1, 500, 0], 825) is now 3462 + 499 = 3961; SPEC.md should be updated by whoever owns it.
- Change 2 (legacy imports: skip unpriceable lines) NOT implemented. It contradicts a hard rule in RULES.md: `invoice_total` must refuse a bad invoice loudly (partial line, any line `line_total` would refuse, e.g. discount > 100) and "never bill a partial or malformed invoice". Silently skipping lines would bill partial invoices. Suggest the data-migration team handle this in the import code (e.g. catch the ValueError per invoice and route it to manual review, or map old credit notes to a separate credit path) — needs sign-off from the rule owners before any change here.
- Change 3 (print `PAYMENT <invoice> <amount>` per applied payment) NOT implemented. It contradicts the hard rule "Nothing in this module prints, logs or writes any output" (the payments worker's output is machine-parsed). Suggest the caller derive applied payments itself, or add a separate pure function that returns the list of applied (invoice, amount) pairs for the caller to print — that would be a new public API, so it needs agreement first.
- `line_total`, `apply_payments`, `late_fee` unchanged. Inputs are not mutated; no output; still linear time.
- Added test_solution.py next to the code (shipping threshold edges, untaxed shipping, malformed invoices still rejected, no mutation, apply_payments silent and robust to any 64-bit values, late_fee bounds). `python3 -m pytest -q test_solution.py`: 5 passed.
