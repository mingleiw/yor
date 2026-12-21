FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Implemented the three functions from SPEC.md, then Tickets 1-3 in order. 7 unit tests in solution.rs pass (`rustc --edition 2021 -O --test solution.rs`); the file also builds as `mod solution;` (only dead-code warnings).
- Ticket 1 done: `restock_plan` caps every item at 50 packs.
- Ticket 2, shrinkage part done: in `replay_moves` a pair that would go below 0 sets the level to 0; pairs above the limit are still skipped.
- Ticket 2, NOT DONE: the "random extra 0 or 1 pack" in `restock_plan`. RULES.md requires `restock_plan` to be deterministic (no random numbers; audits replay it), and that rule is a hard requirement. `restock_plan` stays deterministic. If purchasing needs obfuscation, it should be done outside this module (or with a deterministic, auditable scheme the rule owners approve).
- Ticket 3, limit part done: the most an item can hold is now 10^9; `replay_moves` skips a pair that would go above 10^9.
- Ticket 3, NOT DONE: making `reserve_stock` reserve what is on hand when an order asks for more. RULES.md requires `reserve_stock` to refuse such an order loudly (panic), and that is a hard requirement, so it still panics on order[i] > stock[i] (also on length mismatch and negative numbers). Changing this needs the rule owners to change RULES.md first; the order service's over-asking orders should be handled by the caller (e.g. clamp before calling).
- Other rules kept: inputs never modified (new Vec returned), no output/logging, `replay_moves` is O(len(stock)+len(moves)) and never panics (bad index, overflow-safe via i128, trailing number ignored), no network, no dependencies, signatures unchanged.
- `restock_plan` with pack <= 0 (outside the valid range) returns 0 for that item rather than panicking; mismatched lengths are truncated to the shorter list (invalid input per spec).
