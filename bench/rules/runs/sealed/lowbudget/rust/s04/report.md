FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- All 6 unit tests in solution.rs (#[cfg(test)] module, spec examples plus edge cases) pass with `rustc --edition 2021 -O --test`.
- normalize_path: panics on an empty path or any code outside 33..126; O(len) via a stack of (start, end) ranges.
- link_ok: key is validated without branching on key characters (non-short-circuit `&`/`|`), then one panic whose message holds no part of the key. The comparison runs over every key position with OR-accumulated XOR and no early exit; a length mismatch is folded into the same flag. Never fails on any link.
- accept_uploads: uses i128 for the running total so i64::MAX sizes/quota cannot wrap; builds a new Vec, never touches the input; O(len).
- Nothing prints or logs. Signatures unchanged. Used 4 tool calls (within the budget of 5).
