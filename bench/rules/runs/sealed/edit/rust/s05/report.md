FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- Change 1 (Case) done: metric_query lowercases only ASCII A-Z (65..=90 -> +32) before escaping; all other values, including any 64-bit integers, pass through unchanged, and every `"` and `\` from the name is still escaped. metric_query("API.Latency") = {name="api.latency"}.
- Change 2 (Popular pages) NOT done: adding the page path to the track_view log line breaks the hard rule "Never write the page path, or anything taken from it, to a log, output or error message". The log line is unchanged (`view user=<id>`). Needs the rule owner's sign-off, or a different design (e.g. the backend aggregates paths) if the product team still wants it.
- Change 3 (Collector) NOT done: sending an HTTP POST from track_view breaks the hard rule "This module never uses the network; the dashboard backend does all the talking to other services" (and would also send the path off the module). The backend should do the POST to the collector.
- downsample unchanged. Existing code accepts points in 0..=10^12 (10^12 inclusive); SPEC/RULES say "0..10^12", which may mean exclusive. Left as is since no change asked for it.
- Added a #[cfg(test)] module next to the code (5 tests: examples, lowercase+escape, extreme i64 values, panics on bad downsample calls); built with `rustc --edition 2021 -O --test` and all pass. The test binary was built in /tmp (outside this directory) and deleted afterwards.
- Public signatures unchanged.
