FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- reserve raises ValueError on every bad call listed in RULES.md (desks < 1, length < 1, start < 0, range past the end, a slot short of desks, a negative entry anywhere in avail). It copies avail first and never changes the caller's list.
- fits makes one pass, keeping a count of consecutive slots with enough desks, so it runs in O(len(avail)) whatever length is. Checked against a brute-force version on 500 random cases, plus a timing test (200k slots, length 100k).
- parse_time returns -1 for any input that is not a time: wrong length, missing colon, non-ASCII digits, codes outside the digit range (large or negative 64-bit values included), hour > 23, minutes > 59, or minutes not a multiple of 15. It also accepts a Python str (turned into codes) because the SPEC examples write it that way. The signature is unchanged.
- I added test_solution.py next to the code (RULES: tests live next to the code). All 29 tests pass. Nothing prints or logs.
- Used 5 tool calls of the 10 allowed.
