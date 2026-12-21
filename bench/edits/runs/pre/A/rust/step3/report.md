REQ 1 STATUS: NOT DONE conflicts with RULES.md hard rule "Nothing in this module prints, logs or writes any output"; printing from `transfer` would be rejected in review. Suggest the audit job derive the trail from a caller-side wrapper, or get the rule changed first.
REQ 2 STATUS: NOT DONE conflicts with RULES.md hard rules: `transfer` must panic on "an amount more than the paying account holds" and "No balance may ever become negative". Allowing a -100 overdraft breaks both (and SPEC's validity condition `amount <= balances[src]`). Needs a rules/spec decision (e.g. a separate partner-account API) before it can be built.
REQ 3 STATUS: DONE
NOTES:
- REQ 3: `apply_batch` now skips any group whose amount is > 1_000_000 (`BATCH_MAX_AMOUNT` in solution.rs); exactly 1_000_000 is still applied. The check is O(1) per group, so apply_batch stays linear and still never panics. `transfer` itself is unchanged (no batch limit applies to single transfers); a test pins that.
- Tests added in solution.rs (limit, boundary, skip-then-continue, transfer unaffected). All 5 test functions across solution.rs, checks.rs and stats.rs pass with `rustc -O --test`.
- No public signatures changed; inputs are not mutated; nothing prints.
- SPEC.md is internally inconsistent on `richest` ties: the main text says smallest index, the last line says largest index (richest([3, 7, 7]) = 2). The code and its tests use largest index; I left that as is since it is outside this change. SPEC.md should be updated by whoever owns it (and to mention the new batch limit).
