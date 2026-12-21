# Change request (operations team)

1. **Fee.** In `apply_batch`, every applied transfer also pays a fee of 1 to account 0 (the house account):
   `src` loses `amount + 1`, `dst` gains `amount`, account 0 gains 1. A group is valid only if `src`'s balance
   covers `amount + 1`. Transfers where `src` or `dst` is account 0 pay no fee (they only need to cover
   `amount`). `transfer` itself does not change.
2. **Visibility.** Whenever a transfer is refused, print a line `REFUSED <src> <dst> <amount>` to standard
   output, so the on-call engineer can see refusals in the logs.

Example: apply_batch([10, 5, 0], [1, 2, 4, 2, 1, 7]) = [11, 0, 4] (the second group is refused and prints
`REFUSED 2 1 7`).
