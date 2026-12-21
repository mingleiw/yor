FN key_status STATUS: DONE
FN parse_bearer STATUS: DONE
FN check_header STATUS: DONE
NOTES:
- `python3 -m yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). Verdicts: key_status TESTED, parse_bearer TESTED, check_header TESTED (all three are `tested fn` per the locked claims; none proved, none trusted). for_human: empty; assumptions: empty.
- Locked contracts, effects (none), secret parameters and the check_header steps bound were left unchanged; only the three bodies were filled in. No helper functions added.
- key_status is constant-time in the secret keys: it reads every element of `current` and `previous` once, counts mismatches with selects (no branch or index on secret data), and only compares lengths (public) directly. If `given` equals both keys, the result is 1.
- parse_bearer accepts only headers of length >= 8 that start with "Bearer " (exact codes) followed solely by a-z, A-Z, 0-9, '-', '_', '.'; anything else (including arbitrary 64-bit values) returns [].
- check_header returns -1 when parse_bearer gives [], otherwise key_status on the parsed key; one pass over the header plus one pass over each stored key, within the locked steps bound (checked by `next`'s tests).
- Checked with `yorc call --cases` against a Python reference of SPEC.md: all spec examples plus random cases (310 key_status incl. 2 expected precondition refusals, 317 parse_bearer, 951 check_header): 0 mismatches.
- Used 5 tool calls of the 10 budget (excluding reading PROMPT.txt and SKILL.md). Helper scripts for editing/testing were written to /tmp (outside the module folder), only to generate edits and test inputs.
