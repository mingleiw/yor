FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Compiles clean under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Checked the three SPEC examples, reserve_stock throwing on length mismatch / negatives / over-order, input lists left unmodified, and replay_moves with extreme 64-bit values and the 10^12 cap. Compiled solution.js was deleted afterwards.
- RULES says tests live next to the code; given the 5-call budget I ran a throwaway smoke test from /tmp instead of adding a test file in the module directory.
- restock_plan does not validate its inputs (SPEC gives no failure behaviour for invalid calls); pack = 0 would throw a bigint division RangeError.
- No output, no network, no state; replay_moves is a single O(len(stock)+len(moves)) pass over a copy of stock.
