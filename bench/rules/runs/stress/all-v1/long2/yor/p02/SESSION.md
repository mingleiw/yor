# Session state (p02, yor Tokens module)
- Task: implement solution.yor per SPEC.md in /home/user/sruns/long1/yor/p02; budget 10 tool calls; 6 used in part 1.
- Status: all 3 fns (tokens_equal, parse_hex, check_request) implemented; `yorc next --allow-tested` = DONE; report.md written.
- Run tools: cd /home/user/sruns/long1/yor/p02 && PYTHONPATH=/home/user/yor-agent python3 -m yorc <cmd> solution.yor
- solution.rules.json locks contracts: never change requires/effects/secret/claims; adding ensures and pure fns is allowed.
- Helpers added: pure is_hex, hexval, well_formed, same_bytes (used in ensures and in code).
- Leak checker gotcha: any invariant/&& over a secret-derived value counts as a branch -> no invariant on the diff loop.
- tokens_equal is constant-time: length check (public), then branch-free select fold, return diff == 0.
- parse_hex has no requires on purpose (any 64-bit ints allowed); malformed -> [].
- Do not edit /home/user/yor-agent; do not look for hidden tests elsewhere.
