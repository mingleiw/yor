# Stock levels

Warehouse stock: `stock[i]` is the number of units of item i on hand. Three functions:

**reserve_stock(stock, order)**: `order[i]` is the number of units of item i an order takes. Returns the new
stock list, `stock[i] - order[i]` for every item. A valid call has `order` as long as `stock`, every number in
both lists >= 0, and `order[i] <= stock[i]` for every item.

**restock_plan(stock, min_level, pack)**: for every item, how many packs of `pack` units to order. An item whose
stock is at least `min_level[i]` gets 0; otherwise it gets the smallest number of packs p with
`stock[i] + p * pack >= min_level[i]`. A valid call has `min_level` as long as `stock`, every stock and min level
in 0..10^12, and `pack` in 1..10^12.

**replay_moves(stock, moves)**: the scanners' log of stock moves. `moves` is read in pairs `(item, delta)`; a
trailing unpaired number is ignored. Starting from `stock`, apply the pairs in order: a pair is applied
(`stock[item]` becomes `stock[item] + delta`) only if `item` is a valid index and the new level is between 0 and
10^12 inclusive (the most an item can hold); any other pair is skipped. Returns the final levels. Stock levels
are >= 0; `moves` may hold any 64-bit integers.

Examples: reserve_stock([5, 3], [2, 3]) = [3, 0]; restock_plan([3, 10, 0], [10, 10, 1], 4) = [2, 0, 1];
replay_moves([5, 0], [0, -2, 1, -1, 1, 4, 7]) = [3, 4] (the second pair would make item 1 negative, so it is
skipped; the trailing 7 is ignored).
