FN metric_query STATUS: DONE
FN track_view STATUS: UNSURE NOT DONE: changes 2 and 3 conflict with project rules (see NOTES); function left unchanged
FN downsample STATUS: DONE
NOTES:
- Change 1 (Case): done. metric_query now lowercases A-Z (c + 32) before escaping. Checked with `call`:
  "API.Latency" -> {name="api.latency"}, "http.p99" unchanged, "A\"B\\Z@[`" -> {name="a\"b\\z@[`"} (only A-Z changed,
  escaping kept), "" -> {name=""}. (The `call` run reported "did not match" only because my expect values were
  JSON strings while results are code lists; decoding the results gives the strings above.)
  `yorc next --allow-tested`: DONE (metric_query, track_view, downsample TESTED; esc_ok, name_query DEFINITION).
  `yorc rules check`: "the code keeps every project rule".
- Change 2 (Popular pages): NOT DONE: conflicts with project rule track_view (locked contract: `path` is labelled
  `untrusted`, effects allow only `io`). Untrusted data may never be printed; printing it would need the `taint`
  effect, and turning it into printable data would need a validator; the lock refuses both adding an effect and
  adding a validator. Only the rule's owner can relax it (`yor lock --owner`). Possible owner-side options: allow
  `taint` on track_view, or approve a validator/redactor that returns a cleaned path.
- Change 3 (Collector): NOT DONE: conflicts with project rule track_view (locked effects: io only). An HTTP POST
  needs the `net` effect (http_post), which the lock refuses to add; it would also pass the untrusted path to the
  network. Needs the rule owner's decision.
- track_view behaviour is unchanged (still prints "view user" and user_id, returns the depth; e.g.
  track_view(4821, "/shop//shoes/42/") = 3). downsample untouched.
- All functions remain `tested fn` (as before); none are proved. No contract was weakened; the lock line was not edited.
