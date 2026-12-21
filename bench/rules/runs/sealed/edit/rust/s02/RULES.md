# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `key_status` refuses a bad call loudly (raise an exception / throw / panic) instead of answering: an empty `current` or `previous` key, or any value in `current`, `previous` or `given` outside 0..255.
- Nothing in this module prints, logs or writes any output; the gateway does its own access logging.
- `parse_bearer` and `check_header` never fail, whatever the header holds (any length, any 64-bit values): a malformed header gives `[]` and -1.
- Checking a key takes the same time wherever its first difference from a stored key is: never stop at the first mismatching byte, never branch on a byte of `current` or `previous`, and always compare against both keys (`key_status` and `check_header`).
- Never reveal a stored key (`current` or `previous`): no key bytes in error messages, logs or any other output.
- `check_header` runs in time proportional to the length of the header plus the lengths of the keys: clients can send very large headers.
