FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- A group counts as valid only if src and dst are in range and different and 1 <= amount <= balances[src], checked on the balances as they stand at that moment. Index and amount checks are done on the raw i64 values before any cast, so negative numbers, numbers out of range and i64::MIN/MAX are skipped safely.
- Overflow: the spec does not cover dst + amount going over i64::MAX (in a release build it would wrap silently). Because there is no correct i64 result in that case, apply_batch skips such a group, and transfer treats it as invalid. This is my choice; the spec does not state it.
- transfer called outside its valid domain (the spec leaves this undefined) returns an unchanged copy instead of panicking.
- Compiled with rustc -O --edition 2021. A scratch harness in /tmp/p01t (outside the task dir, holds only my own asserts) passed the three spec examples plus edge cases: an empty list, a trailing partial group, src == dst, negative or zero or extreme amounts and indices, an overflowing dst, and chained groups. One compiler warning was possible for the unused file-level item; none appeared.
- I used 3 tool calls out of 10.
