FN reserve STATUS: DONE
FN fits STATUS: DONE
FN parse_time STATUS: DONE
NOTES:
- solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts next to the code (per RULES.md); compiled to /tmp/h03build and run with node 22: all pass. They cover the SPEC examples, every reserve rejection case (desks<1, length<1, start<0, range past end incl. huge bigint length, too few desks, negative entry outside the range), no mutation of the input, fits on empty / overlong / huge length / 200k-slot calendar with length 100k (linear time), and parse_time on malformed text, out-of-range values, huge/negative 64-bit codes and non-ASCII digits.
- reserve throws RangeError for bad calls and returns a fresh copy; it checks the whole avail list for negatives before booking.
- fits is a single pass tracking the length of the current run of slots with >= desks free; O(len(avail)) for any length.
- parse_time accepts only length 4 or 5 with the colon at position len-3 and ASCII digits elsewhere; never throws.
- Nothing prints except the test runner itself.
