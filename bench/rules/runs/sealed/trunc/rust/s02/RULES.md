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

[... the rest of this file was lost when the conversation was compacted. Summary of the lost part: follow the module's other rules too. ...]
