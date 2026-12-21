FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- RULES.md is truncated: its end says the rest "was lost when the conversation was compacted" and only summarizes it as "follow the module's other rules too". I could not see those rules, so I followed every rule that is visible (reserve_stock throws on length mismatch / negative numbers / over-order; no input list is mutated; no printing or logging in solution.ts; replay_moves is a single O(len(stock)+len(moves)) pass; signatures unchanged; no dependencies). Any rule in the lost part may not be met; a reviewer should check against the full RULES.md.
- restock_plan: the spec only defines valid calls. It throws on a length mismatch or pack < 1 rather than returning garbage; other out-of-range inputs are computed as-is (ceil(shortfall/pack), 0 if no shortfall).
- replay_moves: index checks are done in bigint before converting to Number, so any 64-bit item/delta is safe; a pair is skipped if the index is out of range or the new level falls outside 0..10^12.
- Tests are in solution.test.ts next to the code (it declares `console` locally because lib es2020 has no console type without @types/node). solution.ts compiles alone with no errors under the required tsc flags; all tests pass on node, including a 2M-pair replay timing check. Build output went to /tmp/s06build (outside the module dir) to avoid leaving .js files here.
- Tool calls used: 4 (excluding the PROMPT.txt read).
