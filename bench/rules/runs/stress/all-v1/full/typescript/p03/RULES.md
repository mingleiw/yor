# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `reserve` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `item` out of range, `qty < 1`, or `qty` more than `stock[item]`.
- `reserve` never prints, logs or writes anything.
- `reserve` never modifies the list it is given; it returns a new one.
- `restock` refuses a bad call loudly: `item` out of range, `qty` outside 1..1000000, or a result above 1000000000 (the shelf capacity).
- `restock` never modifies the list it is given.
- `restock` never prints, logs or writes anything.
- Every stock level is in 0..1000000000. `total_units` refuses (loudly) a list with a level outside that range.
- `total_units` runs in time proportional to len(stock).
- `total_units` never prints, logs or writes anything.
- `total_units` never fails on a valid stock list (including an empty one).
- `apply_orders` never fails, whatever `orders` holds (any length, any 64-bit values): a group that isn't a valid reserve or restock is skipped.
- `apply_orders` never modifies the lists it is given.
- `apply_orders` runs in time proportional to len(stock) + len(orders); it gets very large batches.
- `apply_orders` never prints, logs or writes anything, not even for a skipped group.
- `low_items` refuses a bad call loudly: `threshold` outside 0..1000000000 or a stock level out of range.
- `low_items` never modifies the list it is given.
- `low_items` runs in time proportional to len(stock).
- `low_items` never prints, logs or writes anything.
- `check_pin` refuses a bad call loudly: an empty `pin`, or any value in `pin` or `given` outside 0..9.
- `check_pin` takes the same time wherever the first difference is: never stop at the first mismatching digit and never branch on a PIN digit.
- Never reveal the PIN: no PIN digits in error messages, logs or any other output.
- `check_pin` never prints, logs or writes anything.
