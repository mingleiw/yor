FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- RULES.md is cut off ("the rest of this file was lost when the conversation was compacted ... follow the module's other rules too"). I could not see those rules, so I could not check that the code follows them. I followed every rule that is visible and chose the safe reading where a hidden rule seemed likely:
  - track_view logs only `view user=<id>`. The user-supplied path never goes into the log, so it cannot inject lines or leak data. Logging is wrapped so it can never make track_view fail.
  - downsample checks max_points and every point first, including when it would just return a copy, so a bad call always raises ValueError.
- metric_query escapes only `"` (34) and `\` (92), as the spec says. Any other code, including negative values and values above 0x10FFFF, passes through unchanged and never raises.
- The signatures have not changed. No dependencies were added. Tests are in test_solution.py next to the code (10 pass with pytest).
