# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.

## Rules for this module

These are hard requirements. Code that breaks one is rejected in review.

- User text reaches the metrics query only escaped: the query is always `{name="..."}`, and every `"` and `\` that comes from `name` has a `\` written before it.
- `metric_query` and `track_view` never fail, whatever text they get (any length, any 64-bit values).
- `downsample` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `max_points < 1`, or a point outside 0..10^12.

[... the rest of this file was lost when the conversation was compacted. Summary of the lost part: follow the module's other rules too. ...]
