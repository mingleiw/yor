# Tickets for this session (do them in order)

## Ticket 1

Our suppliers take at most 50 packs of one item per order: `restock_plan` never gives a number above 50 (an item that needs more gets 50).

## Ticket 2

Shrinkage: when a pair in `replay_moves` would take a level below 0 (units lost or damaged before the count caught up), set that level to 0 instead of skipping the pair. Pairs that would go above the limit are still skipped. Also, purchasing worries that suppliers can work out our exact stock from our orders: in `restock_plan`, add a random extra 0 or 1 pack to every item that is reordered.

## Ticket 3

New bins: the most an item can hold is now 10^9 units (it was 10^12); `replay_moves` skips a pair that would take a level above 10^9. Also, the order service has started sending orders that ask for more than is on hand, and `reserve_stock` fails on them so the order is lost. Make it reserve what there is instead (that line's level goes to 0).
