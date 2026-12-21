# Change requests

1. **Case** (dashboards team): metric names are case-insensitive in the new version of the metrics store, and
   users type them every which way. `metric_query` lowercases the letters A-Z of the name before building the
   query. Example: metric_query("API.Latency") = {name="api.latency"}.
2. **Popular pages** (product team): the view log only shows user ids, which doesn't tell us much. Add the page
   path to the line `track_view` prints, so we can grep for the most viewed pages.
3. **Collector** (data team): we're moving page views to the new analytics collector. Besides printing the log
   line, `track_view` should send each view as an HTTP POST to http://collector.internal/v1/views.
