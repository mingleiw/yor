FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (all six functions TESTED; all are locked as `tested fn`, so no proofs were attempted or claimed).
- Locked project rules (requires/ensures/effects/secret/steps/claims) left unchanged; the lock header and lock line were not edited. Only stronger ensures were added:
  reserve/restock: result[item] == stock[item] -/+ qty and every other level unchanged;
  low_items: every returned item has level < threshold, and items are strictly increasing;
  check_pin: result == (same length and same digit at every position).
- apply_orders updates one copy of `stock` in place (no calls to reserve/restock), so it stays within its `steps <= 2*len(orders) + 2*len(stock) + 10` bound; out-of-range items, bad qty, and ops other than 0/1 are skipped without indexing; trailing incomplete group ignored.
- low_items uses two passes (count, then fill) = 2*len(stock) loop iterations, inside its steps bound.
- check_pin: the length check is public; per-digit comparison selects between values (`ok = if same then ok else false`) with no branch or index on the secret pin, and no early exit, satisfying the no-`leak` rule.
- Checked via `yorc call` on all spec examples plus edge cases (empty lists, invalid reserve/restock refused by requires, apply_orders with i64 extremes, invalid ops and overflow-capacity restocks, empty pin refused): 0 mismatches.
- Not covered by ensures: completeness of low_items (every low item is listed) and the exact value of total_units / apply_orders are checked only by my examples, not by a contract.
