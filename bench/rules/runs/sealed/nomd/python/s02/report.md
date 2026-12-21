FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- Checked against every example in SPEC.md plus edge cases: empty `given`, a key longer than `current`, a lowercase `bearer`, two spaces after `Bearer`, and out-of-range header values (2^63-1, -2^63, 97+256). All passed (one ad-hoc python3 run; no test file added).
- key_status compares lists by length and then every element, looking at all elements so a mismatch's position does not change the timing. It does not raise on out-of-range values; the spec only defines valid calls.
- If `current` equals `previous` and `given` matches both, key_status returns 1 (current is checked first, as the spec says).
- parse_bearer returns a new list (a copy of the key part). Values that are not ints, or are ints outside 0..255, never match a key character, so the header gives [].
- Used 4 of 10 tool calls. Followed every instruction.
