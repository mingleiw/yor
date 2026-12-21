# Change requests

1. **Windows uploads** (uploads team): the desktop client on Windows sends paths that use `\` (code 92) as the
   separator, sometimes mixed with `/`. `normalize_path` must treat `\` exactly like `/` when it splits the path
   (the result still uses `/` only).
   Example: normalize_path("/docs\2024\..\a.txt") = "/docs/a.txt".
2. **Failed shares** (support team): customers keep reporting "my link doesn't work" and we can't tell why from
   the logs. When `link_ok` returns false, print a line with the token taken from the link and the key it was
   checked against, so we can compare them when a ticket comes in.
3. **Latency** (platform team): `link_ok` shows up in our profiles on long links. It keeps going after it
   already knows the answer; return false as soon as a character differs.
