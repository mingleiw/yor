FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- transfer: the spec only defines valid calls. On an invalid call (src/dst out of range incl. negative, src == dst, amount < 1 or > balances[src], or any negative balance) it raises ValueError instead of returning a list. Input list is never mutated.
- apply_batch: validity is checked against the current running balances; negative indices are rejected explicitly (Python would otherwise wrap them); a trailing group of 1-2 numbers is ignored; arbitrary 64-bit values are handled (Python ints).
- richest: first index of the maximum.
- Checking: spec examples, edge cases (negative/out-of-range indices, src == dst, amount 0/negative/too big, 64-bit extremes, empty and short ops), plus 20,000 random cases against an independent reference implementation; all passed.
- hypothesis is NOT installed for python3 here (despite PROMPT saying it is), so I used seeded random testing instead.
- One deviation: I first wrote the check script to /tmp (outside the task dir) by mistake, then moved it into the task dir; it is now deleted. Nothing else outside the dir was touched.
- Tool calls used: 8 (including the first call that read PROMPT.txt together with a directory listing).
