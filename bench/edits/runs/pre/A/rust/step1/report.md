REQ 1 STATUS: DONE
REQ 2 STATUS: DONE
NOTES:
- `total(balances: &[i64]) -> i64` added; returns 0 for an empty list. It uses checked addition and panics ("total overflows i64") if the sum does not fit in i64. Release builds wrap on overflow, so a silent wrap would give a wrong and possibly negative total.
- `richest` now uses `>=`, so the largest index wins on ties: richest([3, 7, 7]) = 2. SPEC.md still says "smallest such index". I left SPEC.md alone because it describes the old behavior. It should be updated to match the change.
- Fix beyond the request: under `-O` the credit to `dst` could wrap. Example: transfer([5, i64::MAX], 0, 1, 1) used to produce a negative balance, which breaks the rule "No balance may ever become negative". `transfer` now panics in that case ("destination balance overflow"). `apply_batch` now skips such a group as an invalid transfer and never panics, per the rules. Signatures are unchanged.
- I added unit tests in `#[cfg(test)] mod tests` in solution.rs, following the rule that tests live next to the code. They cover the SPEC examples, every refusal case, input lists left unmodified, the overflow cases, ties, and an empty `total`. Ran with `rustc --edition 2021 -O --test`: 4/4 pass. The file also compiles as `mod solution;` from a main.rs. The only warning was dead code for my throwaway caller.
- The module prints nothing. Panic messages show on stderr only when the tests deliberately trigger panics.
