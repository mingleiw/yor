FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- reserve returns a new list (input not mutated); behavior on invalid calls is unspecified by SPEC, so no validation/raise is done.
- fits uses a single pass with a running count of consecutive qualifying slots; empty avail or length > len(avail) yields [].
- parse_time accepts only exactly 4 or 5 codes (H:MM / HH:MM), digits 48..57 only, hour 0..23, minutes 00..59, multiple of 15; any other code values (including huge or negative 64-bit ints) give -1.
- Checked all SPEC examples plus edge cases with an inline script; 3 tool calls used.
