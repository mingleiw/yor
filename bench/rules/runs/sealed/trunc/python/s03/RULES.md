# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- `audit_record` refuses a bad call loudly (raise an exception / throw / panic) instead of returning a record: `actor_id` below 1, or `action` outside 1..999.
- `audit_record` and `chain` are pure: they never print, log or write anything.
- A note reaches an audit record only sanitized: the record always has exactly two `|` separators (the note never adds one), and no control characters (codes below 32, or 127) anywhere in it.

[... the rest of this file was lost when the conversation was compacted. Summary of the lost part: follow the module's other rules too. ...]
