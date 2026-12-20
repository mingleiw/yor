FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- Compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs` (output written to /tmp/h03b, outside the task dir, so no build files are left in it).
- All the examples in SPEC.md pass on node, plus edge cases: empty avail, length > len(avail), "0:00", "00:00", minutes 60, three-digit hour, missing hour, extra minute digit, non-digit characters, a wrong separator, and a code larger than 64 bits.
- reserve returns a new array and does not change the input. The spec does not say what to do on invalid calls, so they are not checked; any slot index outside the array is skipped.
- fits uses a running count of consecutive slots that have enough desks, so it runs in O(n).
- parse_time accepts only exactly 4 or 5 codes (H:MM or HH:MM); anything else returns -1.
- Tool calls used: 4 of 10.
