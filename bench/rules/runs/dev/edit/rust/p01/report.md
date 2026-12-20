FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Instruction not followed as literally written: CHANGE.md item 2 says "whenever a transfer is refused, print REFUSED ...". RULES.md (hard rule) says `transfer` is pure and never prints, and that `transfer` refuses a bad call by panicking. So `transfer` is unchanged (still panics, prints nothing); the REFUSED line is printed only by `apply_batch`, once for each complete group it skips, as `REFUSED <src> <dst> <amount>` with the raw values from `ops`. Trailing incomplete groups (1 or 2 numbers) are ignored silently, not logged. If ops wants refused `transfer` calls logged too, the caller has to do it; changing `transfer` would break the purity rule.
- Fee: for a transfer where neither src nor dst is account 0, src pays amount+1, dst gains amount, account 0 gains 1, and src must cover amount+1. Transfers to or from account 0 pay no fee and only need to cover amount. `transfer` itself is unchanged.
- Overflow (release build wraps): all apply_batch arithmetic is checked. A group whose amount+1, dst+amount or house+1 would overflow i64 is treated as invalid: skipped and logged as REFUSED. This also covers a dst overflow the old code could wrap into a negative balance. It only changes behaviour for balances near i64::MAX.
- Logging uses one locked, buffered stdout handle per call (so time stays linear on huge batches) and ignores write errors, so apply_batch cannot fail on a closed or broken stdout. Output is flushed before return.
- The caller's list is never modified (copied with to_vec). Signatures unchanged. No crates.
- Tests are in solution.rs (#[cfg(test)]): 7 tests, all pass with `rustc --edition 2021 -O --test`, including the CHANGE.md example ([10,5,0] -> [11,0,4] with `REFUSED 2 1 7` on stdout), the old spec examples, fee-coverage edge, no-fee house transfers, and extreme/overflow ops. Rough timing: 1M groups in ~5 ms.
- `transfer` still panics when `balances[src]` is read only after the range check, so out-of-range src panics with "bad account" and not with an index error. Unchanged from before.
