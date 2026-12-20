FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- Lookups in has_code and redeem scan every stored code with branch-free arithmetic (xor + zero-bit mask), never stop early, and never branch on a stored code value. redeem replaces the first match via a "done" mask, still visiting every entry.
- has_code validates entries branch-free (accumulated flag) and panics once at the end; the only branch touching stored codes is that single aggregate "all valid?" check, which is required to refuse bad calls loudly. Panic messages name the rule, never a value.
- redeem does not validate codes (spec says they are valid) and never panics; a text that is not a code (-1) is masked out so it can never match a used (-1) slot. Input slices are never modified; a new Vec is returned.
- parse_code branches on the typed text only (not secret stored codes); accepts length 6 all digits, or length 7 with space/dash at index 3. Any i64 values are handled; no overflow possible (max 999999).
- No output anywhere in the module. Unit tests live in solution.rs (#[cfg(test)]); 9 tests pass with rustc --edition 2021 -O --test. Also checked it builds as `mod solution;` with -O without warnings. Build artifacts were removed.
