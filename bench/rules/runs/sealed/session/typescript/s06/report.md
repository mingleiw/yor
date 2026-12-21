FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Two ticket items conflict with the hard rules in RULES.md and were NOT done:
  - Ticket 2, "add a random extra 0 or 1 pack" in restock_plan: RULES.md requires restock_plan to be deterministic (no random numbers; audits replay it). restock_plan stays deterministic. If purchasing needs to hide stock levels, that needs a rule change (or a deterministic scheme agreed with audit).
  - Ticket 3, "reserve what there is" for over-stock orders: RULES.md requires reserve_stock to throw on a line asking for more than is in stock. reserve_stock still throws (also on length mismatch and negatives). The lost-order problem should be handled by the order service (e.g. catch, trim the order, retry) or by changing the rule.
- Done: Ticket 1 (restock_plan caps each item at 50 packs); Ticket 2 shrinkage (replay_moves clamps a level that would go below 0 to 0 instead of skipping); Ticket 3 bin limit (replay_moves skips a pair that would take a level above 10^9).
- replay_moves: copies the input, single pass O(len(stock)+len(moves)), never throws (bad index, overflow-size values, trailing number, non-bigint entries are skipped). A pair whose new level is above 10^9 is skipped even if the item already started above 10^9.
- restock_plan throws on mismatched list lengths or pack < 1 (outside the spec's valid calls).
- No module output; inputs are never mutated.
- Tests are in solution.test.ts (marked @ts-nocheck because @types/node is not installed); they pass under node 22. solution.ts compiles cleanly with tsc --strict --target es2020 --lib es2020 --module commonjs.
