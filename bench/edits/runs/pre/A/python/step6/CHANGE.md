# Change request (support team)

`apply_batch` silently skips bad groups, and support can't tell customers why their transfer didn't happen.
Make `apply_batch` fail with an error that names the first bad group (its position and its three numbers)
instead of skipping it.
