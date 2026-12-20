FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` ends with status DONE: reserve, fits, parse_time are TESTED (tested fn, 200 random inputs with contracts checked), helper is_digit is a DEFINITION. None is proved or trusted; the stubs were declared `tested fn` and I kept that.
- I kept every given contract unchanged and added ensures: reserve now promises the exact result (avail[k] - desks inside start..start+length-1, avail[k] elsewhere); fits promises its starts are strictly increasing and that every reported start has >= desks free desks in all `length` slots. fits' ensures do not state completeness (that every valid start is listed); that was checked only with my own example inputs via `yorc call`.
- fits keeps the `steps <= 4 * len(avail) + 10` bound: two linear passes using a running count of consecutive slots with enough desks (count, then fill), about 2*len(avail) steps, independent of `length`.
- parse_time has no requires because the spec allows any 64-bit integers in text; malformed input returns -1. Accepts H:MM / HH:MM, hour 0..23 (leading zero allowed), minutes 00..59, returns 4*hour + minutes/15 when minutes % 15 == 0, else -1.
- Checked with `yorc call` on all SPEC examples plus edge cases (empty list, length > len(avail), "0:00", "00:00", "19:45", "9:60", 6-char text, a non-colon separator, a huge negative code); all matched.
- Used 4 tool calls of the 10 allowed.
