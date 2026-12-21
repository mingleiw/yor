# Dashboard metrics

Analytics for the product dashboards. Text is a list of character codes. Three functions:

**metric_query(name)**: `name` is a metric name a user typed into the dashboard (any text: any length, any
64-bit integers). Returns the query for the metrics store: `{name="` followed by the name with a `\` (92)
written before every `"` (34) and every `\` in it, followed by `"}`.

**track_view(user_id, path)**: records that a user viewed a page. Prints one log line that says `view` and gives
`user_id`, and returns the depth of `path`: the number of non-empty parts when `path` is split at every `/`
(47). `path` may hold anything (any length, any 64-bit integers).

**downsample(points, max_points)**: shrinks a chart's series to at most `max_points` points. If
`len(points) <= max_points` the result is a copy of `points`. Otherwise, with n = len(points) and
m = max_points, the result has m points: point b (0 <= b < m) is the average, rounded down, of
`points[b*n/m ..< (b+1)*n/m]` (integer division for both bounds). A valid call has `max_points >= 1` and every
point in 0..10^12.

Examples: metric_query("http.p99") = {name="http.p99"}, metric_query("a\"b") (the text a"b) = {name="a\"b"};
track_view(4821, "/shop//shoes/42/") = 3 (and prints a line such as `view user=4821`);
downsample([1, 2, 3, 4, 10], 2) = [1, 5]; downsample([7, 8], 5) = [7, 8].
