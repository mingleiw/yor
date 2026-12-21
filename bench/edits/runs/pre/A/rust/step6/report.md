REQ 1 STATUS: DONE

NOTES:
- `apply_batch` now returns `Result<Vec<i64>, BatchError>` instead of `Vec<i64>`. If any complete group is bad, it returns
  `Err(BatchError { index, src, dst, amount })` for the FIRST bad group, and gives no partial balances. `index` is the group's
  position counted from 0, so the group is `ops[3*index..3*index+3]`. The three numbers are exactly as given. `BatchError`
  implements `Display` (e.g. "batch group 1 (ops[3..6]) is not a valid transfer: src=0, dst=1, amount=9") and
  `std::error::Error`. If every group is valid, it returns `Ok(final balances)`.
- BREAKING CHANGE for other teams: the signature change means every existing caller of `apply_batch` must be updated (handle the
  `Result`). I chose a typed error over a panic because the change asks for an error that names the group, and a `Result`
  carries that to callers without catch_unwind. It also cannot be ignored silently, since the compiler flags old call sites.
  Callers that relied on bad groups being skipped will now get an error, and none of the batch is applied. Please tell
  downstream teams before this ships.
- What counts as "bad" did not change. Any group that would previously have been skipped is now an error: invalid indices,
  src == dst, amount < 1 or > balance, amount > 1,000,000 (batch limit), or a credit that would overflow i64. A trailing
  incomplete group (1-2 numbers) is still ignored silently, because it is not a group. `apply_batch` still never panics and is
  still linear.
- Kept `apply_one` unchanged on purpose, even though its spec reads "one group as apply_batch applies it". It still applies a
  valid group and returns the balances unchanged for a bad one (no error, same signature), so callers of `apply_one` are not
  affected. Its doc comment and SPEC.md now say this explicitly. If support wants errors there too, that is a separate change.
- `transfer`, `withdraw`, `richest`, `total` and checks.rs are untouched.
- Updated SPEC.md to describe the new `apply_batch` behavior and examples. Pre-existing inconsistency in SPEC.md left as is:
  the original richest paragraph says smallest index on ties, but the later line (and stats.rs) says largest.
- `apply_batch` still assumes, as SPEC says, that starting balances are >= 0. It does not rescan them, so with negative
  starting balances it may accept groups that `valid_transfer` would reject (unchanged pre-existing behavior).
- Verified: compiled with `rustc -O --edition 2021 --test` against checks.rs and stats.rs as sibling modules. All 8 unit tests
  pass (the apply_batch tests were rewritten for Ok/Err, with error cases for every kind of bad group). A sample main printed
  the expected Err/Display and Ok results.
