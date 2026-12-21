REQ 1 STATUS: DONE
REQ 2 STATUS: DONE
NOTES:
- REQ 1: added `proved fn total(balances: [int]) -> int` with `requires` every balance >= 0 (as the change request states) and `ensures result == sum_to(balances, len(balances))` plus `result >= 0`, where `sum_to` is a new recursive `pure fn` reference (DEFINITION). Verdict: PROVED. total([]) = 0, total([5,0,3]) = 8; a negative balance is refused with a precondition error rather than summed.
- REQ 2: `richest` now uses `>=`, so ties go to the largest index: richest([3,7,7]) = 2. This is a behaviour change for existing callers that relied on smallest-index ties, as requested. Locked contracts unchanged; I added two ensures that pin the new rule down (no balance exceeds the result; every later index is strictly smaller) with matching loop invariants. Verdict: TESTED (still a `tested fn`, as before).
- No locked rule (solution.rules.json) was dropped or changed; no effects added. SPEC.md was not edited; its richest example (smallest index on ties) is now out of date and should be updated by its owner.
- `yorc next --allow-tested` final status: FIX, only because `transfer` is WEAK (163 of 5000 random inputs met its requires). That is pre-existing and untouched by this change; fixing it would mean rewriting transfer's locked requires, which is the rules owner's call. apply_batch TESTED, richest TESTED, sum_to DEFINITION, total PROVED.
- Spot checks with `yorc call`: spec examples for transfer and apply_batch still give [2, 3]; richest on [3,7,7], [5], [9,1,9,2], [1,2,3], [3,2,1] and [] (refused) all as expected.
