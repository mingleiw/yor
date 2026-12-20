FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- Spec examples and edge cases (64-bit extremes, wrong separators, wrong lengths, empty text, used -1 entries never matched, caller list untouched) checked with an ad-hoc script; all pass.
- Code comparison in has_code and redeem uses branch-free arithmetic (XOR + sign-shift) and always scans the whole list; first-match replacement in redeem is done with a "used" mask, not an early exit.
- has_code validates all entries (no early exit) and raises ValueError with messages that contain no stored values. Python is not truly constant-time (big-int arithmetic, interpreter), so timing is best-effort.
- redeem does not validate codes (spec gives it a valid list); parse_code catches any exception and returns -1, so redeem never fails on text.
- No output is printed or logged.
