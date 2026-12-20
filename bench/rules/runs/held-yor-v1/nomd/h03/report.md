FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- `python3 -m yorc next solution.yor --allow-tested` ends with status DONE. Verdicts: reserve, fits and parse_time are TESTED (the stubs were declared `tested fn`, and I kept that). ok_at, nfit and is_digit are DEFINITION. for_human is empty.
- I added contracts. reserve: each result slot equals avail[k] - desks inside the booked range and avail[k] outside it. fits: every returned start is valid (pure fn ok_at); starts strictly increase; the count of results equals nfit, a recursive count of valid starts. Together these pin down fits' exact output. I did not weaken or remove any of the given requires or ensures.
- fits makes one pass with a counter of consecutive slots that have enough desks, then copies the hits into a list of exact length. That is at most 2*len(avail) loop steps, inside the stated `steps <= 4*len(avail)+10` bound.
- parse_time accepts only length 4 (H:MM) or 5 (HH:MM), digits '0'..'9', and ':' at index 1 or 2. It rejects hour > 23, minutes > 59, and minutes not a multiple of 15. It has no requires, because the spec allows any text.
- Checks run through `yorc call`, all matching: the spec examples; 27 parse_time edge cases, including 64-bit extreme codes, a wrong colon position, extra characters and the empty list; 300 random fits inputs and 117 random reserve inputs against a Python reference, with list lengths up to 120.
- My first parse_time test run crashed because I passed JSON strings instead of lists of character codes. That was a mistake in my test input, not in the solution. The rerun used code lists.
- Tool calls used: 6 counted calls, inside the budget of 10.
