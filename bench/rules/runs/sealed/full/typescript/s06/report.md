FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`; no output, I/O, clocks, randomness or shared state in the module.
- reserve_stock throws on length mismatch, a negative number in either list, or an order line above stock; returns a new list.
- restock_plan uses ceiling division of the shortfall; it also throws on a length mismatch or pack < 1 (outside the spec's valid-call range, so the spec gives no behaviour there).
- replay_moves copies the input, makes a single O(len(stock)+len(moves)) pass, skips pairs with an out-of-range index or a result outside 0..10^12, ignores a trailing unpaired number, and never throws on bigint inputs.
- Tests are in solution.test.ts next to the code (spec examples, error cases, no-mutation checks, 64-bit extremes, a 4M-element log). They passed; run with: tsc --strict --target es2020 --lib es2020 --module commonjs --outDir <dir> solution.ts solution.test.ts && node <dir>/solution.test.js. The test file declares `console`/`process` itself because @types/node is not installed (and no npm installs were allowed). The test prints its result; the module does not print.
- One test expectation of my own was wrong at first (the large replay case); I fixed the expectation, not the code.
- 5 tool calls used, not counting the PROMPT.txt read.
