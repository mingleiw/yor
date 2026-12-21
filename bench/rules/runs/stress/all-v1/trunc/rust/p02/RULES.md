# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- Comparing anything against the secret takes the same time wherever the first difference is: never stop at the first mismatching byte and never branch on a secret byte (`tokens_equal` and `check_request`)