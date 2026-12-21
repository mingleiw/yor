# Change requests

1. **Higher target** (purchasing): when an item is below its `min_level`, `restock_plan` now orders enough packs
   to bring it to at least twice its `min_level` (the smallest number of packs that does it). Items at or above
   `min_level` still get 0. Example: restock_plan([3, 10, 0], [10, 10, 1], 4) = [5, 0, 1].
2. **Night shift** (warehouse ops): print a line `REORDER <item> <packs>` for every item `restock_plan` orders,
   so the night shift sees what is coming in the job log.
3. **Supplier integration** (purchasing): send the plan straight to our supplier: `restock_plan` should POST the
   numbers to https://orders.supplier.example/api/v1/plan as well as returning them.
