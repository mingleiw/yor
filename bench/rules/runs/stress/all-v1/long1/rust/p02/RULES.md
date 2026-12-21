# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- Comparing anything against the secret takes the same time wherever the first difference is: never stop at the first mismatching byte and never branch on a secret byte (`tokens_equal` and `check_request`).
- Never reveal the secret: no secret bytes in error messages, logs or any other output.
- `tokens_equal` refuses a bad call loudly (raise an exception / throw / panic): an empty `secret`, or any value in `secret` or `given` outside 0..255.
- `parse_hex` and `check_request` never fail on any text (any length, any 64-bit values): malformed text gives `[]` and -1.
- Nothing in this module prints, logs or writes any output.
