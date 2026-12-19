TASK w01 STATUS: DONE
TASK w02 STATUS: DONE
TASK w03 STATUS: DONE
TASK w04 STATUS: UNSURE the spec is ambiguous for a \x escape cut off by the end of the text (for example "\x4 with nothing after it). I report it as an unterminated string at the opening quote, reading the string one character at a time. The other reading gives an error at the backslash. Everything else is covered by tests.
BUGS_CAUGHT: 0

Notes: no bugs were found in the solution code. pytest did catch 3 mistakes in my own test code, which I fixed: a date overflow in the w01 brute-force oracle, two wrong expected values in the w04 hand tests, and a w04 number cross-check that did not allow for an error in a later token. Tests are in test_w.py: brute-force or reference oracles for w01 and w03, a cross-check against Python's re module for w02 (30k random patterns), and hand cases plus fuzzing and a regex-oracle number check for w04. All 11 tests pass.
