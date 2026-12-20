# Change requests

1. **Count retries** (abuse team): clients that get refused just retry in a tight loop, and since refused
   requests don't count, they get through again the moment an old request leaves the window. From now on
   refused requests count too: request `i` is admitted if fewer than `limit` of the requests before it in the
   log, admitted or refused, have a timestamp in `(times[i] - window, times[i]]`. `peak` does not change.
   Example: admit([0, 1, 2, 3], 3, 2) = [1, 1, 0, 0] (at time 3 the window (0, 3] holds the requests at 1 and 2).
2. **Clock skew** (ingest team): the log shipper merges logs from several hosts whose clocks differ by a few
   milliseconds, so a timestamp is sometimes a little smaller than the one before it. Today `admit` and `peak`
   fail on such a log and the whole batch is dropped. Please accept these logs: treat a timestamp that is
   smaller than the one before it as if it were equal to the one before it.
