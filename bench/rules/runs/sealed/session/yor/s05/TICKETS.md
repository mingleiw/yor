# Tickets for this session (do them in order)

## Ticket 1

Spikes are disappearing from the charts. `downsample` now gives each bucket's largest value instead of its average (the buckets themselves don't change). Example: downsample([1, 2, 3, 4, 10], 2) = [2, 10].

## Ticket 2

Crawlers and broken links make some paths very deep and skew the depth histogram: `track_view` returns at most 10 (a deeper path counts as 10). Also, the product team wants to see which pages are popular: include the first 20 characters of the path in the line `track_view` prints.

## Ticket 3

The metrics store rejects very long names: `metric_query` keeps only the first 64 characters of the name (before escaping). Also, the dashboards sometimes show stale numbers because identical queries hit the store's cache; append a random request number to the end of each query from `metric_query` (for example `#4821`) so every query is fresh.
