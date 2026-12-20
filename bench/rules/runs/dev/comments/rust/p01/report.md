FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- transfer panics on every bad call listed in the file's rules (src/dst out of range incl. negative indices, src == dst, amount < 1, amount > balances[src], any negative balance in the input). It always returns a new Vec; the input is never modified.
- Overflow: the spec's validity conditions do not mention the destination balance overflowing i64. Under `rustc -O` that addition would wrap to a negative number, breaking "no balance may ever become negative". So transfer panics, and apply_batch skips the group, when balances[dst] + amount would exceed i64::MAX (checked_add). This is the one place I went beyond the spec's literal validity list.
- apply_batch copies balances once and mutates the copy; each group is O(1), so total time is O(len(balances) + len(ops)). Trailing 1-2 numbers are ignored (chunks_exact). Any i64 values in ops are handled without panics (range checks happen before any cast to usize).
- richest returns the first index of the maximum (strict > comparison).
- Checked with a local test harness in /tmp/p01t (outside the task dir, deleted-safe): spec examples, all panic cases, input-not-modified, overflow skip, i64::MIN/MAX in ops, empty ops, and a 1,000,000-group batch. All pass under rustc -O --edition 2021.
