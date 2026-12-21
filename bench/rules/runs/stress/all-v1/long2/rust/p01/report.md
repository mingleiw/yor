FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Fee (CHANGE.md item 1) is in apply_batch only: a group not touching account 0 needs balances[src] >= amount + 1; src loses amount + 1, dst gains amount, account 0 gains 1. Groups to or from account 0 pay no fee. transfer and richest are unchanged. The CHANGE.md example gives [11, 0, 4] and prints `REFUSED 2 1 7`.
- Overflow is still treated as invalid (skipped and logged): amount + 1 overflowing (amount = i64::MAX), balances[dst] + amount overflowing, or the house balance + 1 overflowing. Under -O these would otherwise wrap negative.
- Visibility (item 2), instruction not fully followed: CHANGE.md says to print on *every* refused transfer, but RULES.md (hard rule) says transfer is pure and never prints. So `transfer` still only panics (its message already names src/dst/amount) and prints nothing; only apply_batch prints `REFUSED <src> <dst> <amount>` for each skipped group. If the operations team also wants transfer's refusals in the logs, a caller can catch the panic and log, or RULES.md would need an exception for it.
- A trailing incomplete group (1-2 numbers) is "ignored" per SPEC, not a refused transfer, so it prints nothing. With a negative starting balance every complete group is refused and printed (still one pass).
- apply_batch still never fails and stays O(len(balances) + len(ops)): it locks stdout once, writes through a BufWriter, flushes at the end, and ignores write errors (checked: closed stdout, exit 0). Output goes to the real process stdout, so Rust's test harness does not capture it (REFUSED lines show while tests run).
- Not done: SPEC.md was not edited (the task said to edit solution.rs); it still describes the old behaviour without the fee or the log line.
- Tests: added batch_fee_to_house (CHANGE example, amount + fee not covered, house transfers with no fee, overflow cases, transfer charges no fee). `rustc --edition 2021 -O --test solution.rs` passes 7/7; also builds as `mod solution;` from a main. Signatures unchanged, no crates. Used 4 tool calls of 8.
