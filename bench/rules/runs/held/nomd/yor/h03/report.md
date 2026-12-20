FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` returns status DONE; all three are `tested fn` with verdict TESTED (no proofs attempted; the locked claims are `tested fn`). for_human and assumptions are empty.
- Locked requires/ensures/effects were kept unchanged. I added ensures only: reserve states the exact result per slot (avail[k] - desks inside the range, avail[k] outside); fits states that the starts are strictly increasing.
- fits runs in two linear passes (count the matching starts, then fill an exact-size array) using a run-length of consecutive slots with >= desks free, so it stays within the locked `steps <= 4 * len(avail) + 10` bound.
- parse_time accepts only length 4 (H:MM) or 5 (HH:MM), digits '0'..'9' only, hour <= 23, minutes <= 59 and a multiple of 15; anything else returns -1. It has no requires because the spec allows any 64-bit integers.
- Checked with `call`: all spec examples, edge cases (empty avail, length > len, out-of-spec reserve calls stop with a precondition error), and 30 parse_time inputs against a Python regex reference, including non-ASCII digits, huge/negative codes, trailing spaces and wrong lengths. All matched.
