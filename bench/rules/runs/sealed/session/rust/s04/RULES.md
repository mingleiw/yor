# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `normalize_path` refuses a bad path loudly (raise an exception / throw / panic) instead of returning something: an empty path, or a path holding any character outside 33..126 (no spaces, control characters or non-ASCII).
- Never modify a list the caller passed in (the upload service keeps using it); build and return a new one.
- Checking a link against the share key takes the same time wherever the first differing character is: never stop at the first mismatch and never branch on a character of the key.
- Nothing in this module prints, logs or writes any output.
- `normalize_path` runs in time proportional to len(path); some clients send very long paths.
- `link_ok` never fails on any link and `accept_uploads` never fails on any sizes or quota (any length, any 64-bit values): a bad link gives false and a bad file is rejected.
- `link_ok` refuses a bad key loudly (raise / throw / panic): an empty key, or a key holding any character that is not an ASCII letter or digit.
- Never reveal the share key: no part of it in error messages, logs or any other output.
- `accept_uploads` runs in time proportional to len(sizes); batches can hold hundreds of thousands of files.
