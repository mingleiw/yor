FN metric_query STATUS: DONE
FN track_view STATUS: DONE
FN downsample STATUS: DONE
NOTES:
- `yorc next solution.yor --allow-tested` reports DONE: esc_ok and name_query are DEFINITION; metric_query, track_view and downsample are TESTED (their locked claim is `tested fn`, so none is proved).
- Spec examples checked with `yorc call`: metric_query("http.p99"), a"b, a lone \ and empty text give the right escaped queries; track_view(4821, "/shop//shoes/42/") = 3 and prints `view 4821`; downsample([1,2,3,4,10],2) = [1,5], downsample([7,8],5) = [7,8], downsample([1..7],3) = [1,3,6].
- track_view's log line is `view <user_id>` (print with spaces), not `view user=4821`; the spec only gives that as an example ("a line such as"). The untrusted path is never printed.
- metric_query and track_view have no requires because the spec puts no limit on their inputs (int is unbounded). The locked contracts and lock line were not changed.
- downsample returns `points` itself when it is short enough (arrays are values, so this is a copy); otherwise sums each bucket in O(n) total. The `cnt > 0` guard never triggers when n > m, and only avoids a division by zero.
