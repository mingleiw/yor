FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (admit: TESTED, peak: TESTED; for_human empty). Both stay `tested fn` as given; locked contracts (solution.rules.json) unchanged, no contracts added or weakened.
- admit: keeps the timestamps of admitted requests in order and a pointer to the first one still inside (times[i] - window, times[i]]; since times is non-decreasing, every earlier admitted timestamp is <= times[i], so the count is cnt - lo. Linear (<= 2n loop iterations), within the locked `steps <= 3n + 10` bound.
- peak: two-pointer sliding window; the best window can always end at some timestamp. Linear.
- Checked with `yorc call` against a brute-force Python reference (written in /tmp, outside the module) on the spec examples plus 400 random cases per function: 0 mismatches; invalid inputs (unsorted, negative timestamp, window 0, limit 0) are refused by the requires. Also ran n = 3000 inputs to check the step bound holds.
- The ensures only state length/0-1 values and 0 <= peak <= len; they do not pin down the exact result (no executable spec was added).
