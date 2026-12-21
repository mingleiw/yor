# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `transfer` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `src` or `dst` out of range, `src == dst`, `amount < 1`, `amount` more than `balances[src]`, or a negative balance anywhere in `