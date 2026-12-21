FN normalize_path STATUS: DONE
FN link_ok STATUS: DONE
FN accept_uploads STATUS: DONE
NOTES:
- All three functions implemented per SPEC.md; checked against every SPEC example plus edge cases ("...", "/", empty/short links, a value out of the 64-bit range in a link, negative quota, near-max sizes, empty list). All gave the expected results.
- Only valid inputs are defined by the spec. Invalid inputs are not rejected; they are processed the same way (normalize_path on an empty path returns "/").
- Python ints are unbounded, so sums in accept_uploads cannot overflow.
- Used 4 tool calls out of 10. All instructions followed.
