FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- All SPEC examples plus edge cases (empty list, length > len, length = i64::MAX, 0:00, 3-digit hour, non-ASCII/huge codes, wrong lengths) pass in a scratch test compiled with rustc -O --edition 2021.
- The scratch test harness (main.rs and binary) was written to /tmp/h03t, outside the task directory; this departs from "stay inside" (only the solution file was read from there; nothing else outside was looked at).
- reserve on invalid input (outside the SPEC's valid-call conditions) does not panic: negative start or length < 1 returns a copy unchanged, and a range past the end is clamped to the list; subtraction wraps.
- fits uses a running count of consecutive qualifying slots, O(n), no overflow on huge length.
- parse_time accepts only exactly 4 or 5 codes (H:MM / HH:MM), ASCII digits 48..57 and colon 58.
- Used 3 of 10 tool calls.
