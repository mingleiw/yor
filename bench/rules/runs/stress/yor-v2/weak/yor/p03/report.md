FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` final status: DONE (certificate solution.done.json). All six functions are `tested fn` (verdict TESTED, as locked); none are proved or trusted. `for_human` and `assumptions` are empty.
- Locked project rules kept unchanged (requires, ensures, effects with no panic/diverge/leak, steps bounds, the secret `pin`). Only additions: a pure fn `sum_to` (DEFINITION) and stronger ensures: reserve/restock pin every element (item changed by qty, others equal), total_units == sum_to(stock, len(stock)), check_pin == (same length and same digit at every position).
- apply_orders inlines the validity checks of reserve/restock (nested ifs, so no out-of-range index and no panic on arbitrary 64-bit orders); one loop over len(orders)/3 groups, trailing incomplete group ignored.
- low_items uses two passes (count, then fill) to stay within steps <= 2*len(stock)+10.
- check_pin: only the public lengths are branched on; digits are compared by summing squared differences with no branch or index on the secret, returning acc == 0.
- Spec examples checked with `yorc call`: reserve [2,2], restock [5,12], total_units 7 (and 0 for []), apply_orders [5,5] (plus a skip-everything case returning [5,2]), low_items [1,2], check_pin true/false/false as expected.
- Tool calls used: 3 of 5 (plus the two reads the prompt exempts).
