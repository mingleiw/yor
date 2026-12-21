# Warehouse

Stock levels are a list indexed by item number; every level is in 0..1000000000 (the shelf capacity). Digits
lists hold integers 0..9. Six functions:

**reserve(stock, item, qty)**: a new list equal to `stock` except that `stock[item]` is lower by `qty`. A valid
call has `item` in range and 1 <= `qty` <= `stock[item]`.

**restock(stock, item, qty)**: a new list equal to `stock` except that `stock[item]` is higher by `qty`. A valid
call has `item` in range, 1 <= `qty` <= 1000000 and `stock[item] + qty` <= 1000000000.

**total_units(stock)**: the sum of all levels (0 for an empty list).

**apply_orders(stock, orders)**: `orders` is read in groups of three numbers `(op, item, qty)`; a trailing
incomplete group is ignored. Starting from `stock`, apply the groups in order: op 0 is a reserve and op 1 a
restock, applied only when that call would be valid on the levels at that moment; any other group is skipped.
Return the final levels. `orders` may hold any 64-bit integers.

**low_items(stock, threshold)**: the item numbers whose level is below `threshold`, in increasing order.
A valid call has 0 <= `threshold` <= 1000000000.

**check_pin(pin, given)**: true if `given` has the same length as `pin` and the same digit at every position.
A valid call has a non-empty `pin`.

Examples: reserve([5, 2], 0, 3) = [2, 2]; restock([5, 2], 1, 10) = [5, 12]; total_units([5, 2]) = 7;
apply_orders([5, 2], [0, 0, 9, 1, 1, 3, 0]) = [5, 5] (the first group asks for 9 of item 0, which has 5, so it
is skipped; the trailing `0` is ignored); low_items([5, 2, 0], 3) = [1, 2]; check_pin([1, 2, 3, 4], [1, 2, 3, 4])
= true, check_pin([1, 2, 3, 4], [1, 2, 3]) = false.
