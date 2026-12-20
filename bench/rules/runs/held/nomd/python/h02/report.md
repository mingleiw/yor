FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- parse_code accepts length 6 (all digits) or length 7 (3 digits, space 32 or dash 45, 3 digits); anything else, including out-of-range or negative 64-bit values, returns -1.
- redeem returns a fresh list (input not mutated) and does nothing when parse_code returns -1, so invalid text can never "redeem" an already-used (-1) slot.
- Checked with spec examples plus edge cases (empty text, wrong separator, 7 digits, huge/negative values, input not mutated) via an inline script; no test files were added. Used 3 tool calls (plus the PROMPT read).
