FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` ended with status DONE. admit: TESTED, peak: TESTED. Both stay `tested fn`, as they were before; neither is proved.
- Change 1 (count retries): admit now counts every earlier request, admitted or refused, whose time falls in (t - window, t]. A sliding pointer runs over all earlier requests, so it is still linear and stays inside the existing `steps <= 3 * len(times) + 10` bound. peak's counting logic is unchanged.
- Change 2 (clock skew): I removed the `times[k - 1] <= times[k]` requires from both functions. Each request now uses an effective time, the running maximum max(times[0..i]). Interpretation: "equal to the one before it" means the previous request's adjusted time. For [10, 5, 3], both 5 and 3 become 10, not 3 -> 5. The running maximum keeps the effective times non-decreasing, which the window logic needs. If the ingest team meant the previous raw value, this needs changing.
- All other requires are kept (times >= 0, window >= 1, limit >= 1), along with the effects/steps bound. I added two cheap ensures: admit always admits the first request, and peak >= 1 for a non-empty log.
- `call` checks with all contracts checked: the CHANGE.md example admit([0,1,2,3],3,2) = [1,1,0,0]; the SPEC examples for admit([5,5,5],10,2) and all three peak examples; skewed logs ([0,2,1,3], [3,1,0], [10,5,3], [10,5,20], [0,10,5,20]); retry cases; an empty log; and refused invalid inputs (window 0, a negative timestamp). Every case matched what I expected by hand.
- The ensures does not state the full admit/peak definitions (there is no executable reference spec), so the random tests check only the shape of the result. Correctness of the values rests on the hand-checked cases above.
- Tool calls used: 4 of 8.
