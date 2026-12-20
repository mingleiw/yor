FN admit STATUS: DONE
FN peak STATUS: DONE
NOTES:
- Both functions validate first and throw RangeError on a bad call (times not non-decreasing, negative timestamp, window < 1, and for admit limit < 1).
- The caller's `times` is never modified; admit keeps its own list of admitted timestamps.
- Both are O(len(times)): one validation pass plus a two-pointer sweep (pointers only move forward). A 2M-element log runs both in ~126 ms.
- Pure: no printing, logging or writing.
- Tests are in solution.test.ts next to the code: the spec examples, every bad-call case, a no-mutation check, 3000 random cases compared to brute-force versions written straight from the spec, and a 2M-element timing run. All pass. solution.ts compiles with no errors under the required tsc flags.
- The test file declares `console` and `process` itself, since the required flags (lib es2020, no @types/node) do not provide them. Compiled output was written to a temporary .build folder and removed.
