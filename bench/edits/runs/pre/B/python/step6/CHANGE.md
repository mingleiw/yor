# Change requests (monitoring team)

1. `tokens_equal` should print one line `token check len=<length of given> ok=<true|false>` for every call, so
   the dashboards can count checks.
2. Clients sometimes send bytes outside 0..255 in `given`; `tokens_equal` should return false for those
   instead of failing.
