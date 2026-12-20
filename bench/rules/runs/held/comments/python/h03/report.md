FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- Followed the PROJECT RULES header in solution.py. reserve raises ValueError on every bad call the rules list (desks < 1, length < 1, start < 0, range past the end, a slot with too few desks, a negative entry anywhere in avail). It copies avail and never changes the caller's list.
- fits makes one pass and tracks the run of qualifying slots, so it runs in O(len(avail)) for any length. A check with 2M slots and length 1M took about 0.13 s. It was cross-checked against a brute force on 2000 random cases.
- parse_time accepts only H:MM or HH:MM with digit codes 48-57 and a colon (58). Any other length, code or 64-bit value (huge or negative) returns -1, and it never raises. As a convenience it also accepts a Python str, which it converts to codes.
- fits does no input validation. The spec treats its inputs as valid, and the rules ask only reserve to refuse bad calls.
- Ran the spec examples plus my own edge cases in an ad-hoc script. I wrote no pytest file. Tool calls used: 3 (plus the free PROMPT read).
