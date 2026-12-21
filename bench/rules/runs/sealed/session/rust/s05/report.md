FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- Spec implemented, then tickets 1-3 in order. 7 unit tests in solution.rs (`#[cfg(test)]`), all pass with `rustc --edition 2021 -O --test`.
- Ticket 1 done: downsample returns each bucket's max (same bucket bounds b*n/m .. (b+1)*n/m, computed in u128 so there is no overflow).
- Ticket 2, part 1 done: track_view caps depth at 10.
- Ticket 2, part 2 NOT done: printing the first 20 characters of the path breaks the hard rule "Never write the page path, or anything taken from it, to a log". The log line stays `view user=<id>`. Popular-page reporting needs a design that does not log raw paths (e.g. an allow-list of known routes) and should go back to the product team.
- Ticket 3, part 1 done: metric_query keeps the first 64 characters of name, before escaping (escaping still applies to every " and \ kept).
- Ticket 3, part 2 NOT done: a random request number in the query breaks the hard rule that metric_query is deterministic (no random numbers), and changes the required `{name="..."}` query shape. Cache staleness should be fixed on the store/backend side (e.g. cache TTL or a cache-bypass option there).
- Assumption: "every point in 0..10^12" read as inclusive 0 <= p <= 10^12 (the spec writes exclusive ranges as `..<`). downsample validates max_points >= 1 and every point (also when no shrinking is needed) and panics otherwise.
- metric_query and track_view never panic for any length or any i64 values; the path is never printed, including in errors.
