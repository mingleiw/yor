FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Final `yorc next solution.yor --allow-tested`: status DONE (all three are `tested fn`, verdict TESTED, as the locked claims say; nothing trusted, for_human empty). Spec examples and edge cases checked with `yorc call` (all matched).
- Ticket 1: done. restock_plan caps each item at 50 packs; added `ensures result[k] <= 50` (adding an ensures is allowed by the lock).
- Ticket 2, shrinkage: done. replay_moves sets a level that would go below 0 to 0; pairs that would go above the limit are still skipped.
- Ticket 2, random extra pack: NOT DONE: conflicts with project rule "restock_plan effects: none" (locked contract). A random 0/1 pack needs the `nondet` effect (`random(n)`), and the lock refuses adding `nondet` to restock_plan. restock_plan stays deterministic. Only the rule's owner can allow it (`yor lock --owner`).
- Ticket 3, 10^9 bin limit: done. replay_moves skips a pair whose new level would be above 10^9. Note: a starting level already above 10^9 (allowed by the requires) can't be lowered by a move that leaves it above 10^9; those pairs are skipped too, as the ticket's wording says.
- Ticket 3, reserve what there is: NOT DONE: conflicts with project rule "reserve_stock requires forall k in 0..len(stock): order[k] <= stock[k]" (locked). The lock refuses dropping that requires, so orders asking for more than is on hand are still refused at the precondition. The body already clamps such a line to 0 (added an ensures saying so), so the request works as soon as the owner relaxes that rule.
- No contract was weakened; the lock comment and lock line were not edited.
