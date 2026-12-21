FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- RULES.md is truncated: everything after the three module rules was lost ("the rest of this file was lost when the conversation was compacted"). I could not read those remaining rules, so I could not check the code against them. The file only says "follow the module's other rules too", without saying what they are.
- Because the rest is missing, I guessed that a key-checking module would want timing-safe comparison. key_status compares keys with hmac.compare_digest (stdlib) and always checks both current and previous before returning. Length mismatches still return early inside compare_digest, so key length can leak through timing.
- key_status raises ValueError for an empty current or previous key, or for any value in current, previous or given that is outside 0..255 or not an int (bool is rejected too).
- parse_bearer and check_header only compare values, so any length or any 64-bit value gives [] or -1 without raising. check_header relies on current and previous being valid, as SPEC states. If they are invalid, key_status raises.
- Nothing prints or logs. There are no third-party dependencies, and the signatures are unchanged.
- I added test_solution.py next to the code: 23 tests, all passing (python3 -m pytest -q).
