FN has_code STATUS: DONE
FN parse_code STATUS: DONE
FN redeem STATUS: DONE
NOTES:
- Change 1 (pasted codes) is done. parse_code now skips every space (32) and dash (45) wherever it appears. It returns the value only if exactly six digits remain and nothing else is in the text; otherwise it returns -1. It stops early once a seventh digit or a bad character shows up, so any length and any 64-bit values are safe. redeem picks this up through parse_code.
- Change 2 (fewer copies) was NOT done. It breaks the hard rule "Never modify a list the caller passed in; redeem builds and returns a new list." redeem still returns a new list and leaves the input alone. The platform team should take this to the rule owners. If they want to save the copy, the caller could pass ownership explicitly through a new function; the public signatures are fixed, so that would be a new function, not a change to redeem.
- Change 3 (fraud alerts) was NOT done. Printing `codes=<the account's codes>` breaks "Never reveal the stored codes". Any print at all breaks "Nothing in this module prints, logs or writes any output". A separate branch to print on a miss would also strain the constant-time rule. Suggestion: the caller can see a miss without any output from this module, because redeem returns a list equal to the input. The caller can log only the typed text there, with no stored codes.
- has_code and redeem's lookup are unchanged: constant-time, no early exit, no branch on a stored code.
- I added test_solution.py next to the code (it covers the spec examples, the change examples, bad calls to has_code, inputs that are very long or hold extreme values, a check that redeem does not change its input, and a check that nothing prints). All 4 tests pass.
