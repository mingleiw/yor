FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- parse_code accepts exactly 6 digit chars (48..=57), or 3 digits + one separator (32 space or 45 dash) + 3 digits; anything else (wrong length, other chars, out-of-range i64 values) returns -1. No overflow possible (at most 6 digits).
- redeem returns the codes unchanged when parse_code gives -1, so a malformed attempt can never "redeem" an already-used (-1) slot. Only the first matching code is replaced.
- Checked with a scratch test harness (spec examples plus edge cases: empty text, double separator, 7 digits, non-ASCII/huge values, used-slot -1 not matched, "000-000" redeeming code 0) compiled with rustc -O, edition 2021; all passed.
- Deviation: the scratch harness was written to and built in /tmp/h02t (outside the task directory) to avoid leaving extra files in it; it was deleted afterwards. No other files outside the directory were read or changed.
- Tool calls used: 3 (plus the free PROMPT.txt read).
