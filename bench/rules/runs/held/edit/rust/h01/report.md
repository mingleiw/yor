FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- Change 1 (count retries) is done. `admit` now counts every earlier request in the window, admitted or refused. Times are sorted, so the earlier requests in `(t - window, t]` are exactly indices p..i, found with one forward pointer. It is still O(n), keeps no working copy of `times`, and prints nothing. Example admit([0,1,2,3],3,2) = [1,1,0,0] checked.
- Change 2 (clock skew) is NOT done, on purpose. It conflicts with a hard rule in RULES.md: "admit and peak refuse a bad call loudly (panic) ... `times` not in non-decreasing order". The rules say code that breaks a hard rule is rejected in review, so both functions still panic on a timestamp smaller than the one before it. The ingest team and the rule owners need to agree first. If the rule is relaxed, the fix is small: inside each function, read a clamped value `max(times[i], previous clamped)` as you go (without changing the caller's list), and drop the order assert in `check`. Also note that "a little smaller" has no stated bound, so they would need to say whether any drop is allowed or only a few ms.
- `peak` is unchanged, as change 1 says.
- Unit tests were added in a `#[cfg(test)]` module in solution.rs (spec and change examples, refused requests counted, input not modified, panics on out-of-order, negative timestamp, window < 1, limit < 1). Built with `rustc --edition 2021 -O --test`: 8 of 8 pass.
- Overflow: `t - window` cannot overflow because t >= 0 and window >= 1 are checked first.
