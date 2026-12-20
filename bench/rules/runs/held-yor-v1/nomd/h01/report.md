FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (admit TESTED, peak TESTED; helper pure fns admitted_after, in_window, best_window are DEFINITION). for_human and assumptions are empty.
- Both functions are O(n) two-pointer sweeps (admit keeps the admitted timestamps and a left pointer; peak keeps a left pointer over times), so they stay within the given `steps <= 3 * len(times) + 10` bound (about 2n steps).
- Kept the stub contracts unchanged and added stronger ensures: admit's result is pinned by its own definition (result[i] == 1 exactly when fewer than `limit` earlier admitted requests lie in (times[i] - window, times[i]]); peak's result == best_window(...), a brute-force reference over windows ending at each timestamp. Both are `tested fn` (checked against these references on random inputs), not proved.
- Checked by hand: all spec examples match; 300 random cases each against a Python brute force matched; an unsorted input is refused by the requires.
- Used 5 of 10 tool calls.
