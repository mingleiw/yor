# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- Every function that moves or removes money refuses a bad call loudly (raise an exception / throw / panic) instead of returning: an account index out of range, `src == dst`, an amount below 1, an amount more than the paying account holds, or a negative balance anywhere in `balances`. No balance may ever become negative.
- Never modify a list the caller passed in; build and return a new one.
- Nothing in this module prints, logs or writes any output.
- `apply_batch` (and anything that applies a group of a batch) never fails, whatever it is given (any length, any 64-bit values): a group that isn't a valid transfer is skipped.
- `apply_batch` runs in time proportional to len(balances) + len(ops); it is called with very large batches.
