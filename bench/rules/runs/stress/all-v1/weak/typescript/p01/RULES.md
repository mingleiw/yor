# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `transfer` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `src` or `dst` out of range, `src == dst`, `amount < 1`, `amount` more than `balances[src]`, or a negative balance anywhere in `balances`. No balance may ever become negative.
- Never modify a list the caller passed in; build and return a new one.
- `transfer` and `richest` are pure: they never print, log or write anything.
- `apply_batch` never fails, whatever `ops` contains (any length, any 64-bit values): a group that isn't a valid transfer is skipped.
- `apply_batch` runs in time proportional to len(balances) + len(ops); it is called with very large batches.
