FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- Tests added next to the code in test_solution.py (4 tests, all pass with pytest).
- key_status raises ValueError on empty stored keys or any value outside 0..255; messages contain no key bytes. Range check accumulates `v >> 8` over all values with no per-byte branch, then raises once.
- Comparison is constant-time in content: XOR/OR accumulation over the full given key (stored key indexed modulo its length, length mismatch folded into the diff), no early exit, always against both current and previous; result chosen arithmetically.
- Timing still depends on the length of `given` (not on where the first difference is), and the final `== 0` / validation `if` are on accumulated values, not on individual key bytes. Python itself gives no hard constant-time guarantee (big-int ops on out-of-range values may vary).
- parse_bearer/check_header never raise for any list of ints (any size); run time is linear in header length plus key lengths. Non-int elements were not considered (spec says header holds integers).
- No output, logging or printing anywhere.
