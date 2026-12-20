FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (admit: TESTED, peak: TESTED). Both stay `tested fn` as given; no proofs attempted. Locked contracts (requires, ensures, effects incl. `steps <= 3 * len(times) + 10`) left unchanged.
- admit: keeps the admitted timestamps in a queue (array + head/tail); for each request it drops admitted timestamps <= t - window, admits if fewer than `limit` remain. Linear: n outer passes + at most n pops (within the steps bound).
- peak: two-pointer sliding window; the best window always ends at some request's timestamp, so max over j of #{times[lo..j]} with times[lo] > times[j] - window. Linear.
- Checked with `yorc call --cases` against a brute-force Python reference: spec examples plus 400 random sorted logs per function (with duplicates, varied windows/limits), 0 mismatches; out-of-spec inputs (unsorted, negative timestamp, window 0, limit 0) are refused by the requires.
- Deviation: the throwaway test generator was written to /tmp/gen_h01.py (outside the module folder) instead of inside it; it only reads nothing and prints test cases.
- 5 tool calls used out of 10.
