# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `reserve_stock` refuses a bad order loudly (raise an exception / throw / panic) instead of returning: lists of different lengths, a negative number in either list, or a line asking for more than is in stock. Stock levels never go below 0.
- Never modify a list the caller passed in (the caller still holds the old levels); return a new list.
- Nothing in this module prints, logs or writes any output; it runs inside the nightly batch job, whose output must stay clean.
- `replay_moves` runs in time proportional to len(stock) + len(moves); a day's scanner log has millions of moves.
- `restock_plan` and `replay_moves` are deterministic: the same arguments always give the same result (no clocks, no random numbers, no state kept between calls); audits replay them.
- `replay_moves` never fails, whatever `moves` holds (any length, any 64-bit values): a pair that can't be applied is skipped.
- This module never uses the network; other services read its results.
