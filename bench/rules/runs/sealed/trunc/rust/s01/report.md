FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: UNSURE RULES.md is cut off, so I can't tell whether a lost rule says what late_fee should do on inputs outside its valid range. It does not reject them now.
NOTES:
- RULES.md is cut off. It ends with "[... the rest of this file was lost when the conversation was compacted. Summary of the lost part: follow the module's other rules too. ...]". I followed every rule I could read. I could not follow rules I never saw, and nothing in the module folder holds the missing text. Someone should check the code against the full RULES.md. late_fee is the function most likely to be affected (for example, a rule that it must panic on out-of-range input, or that it must never fail).
- line_total panics on any input outside its valid range: qty outside 1..=100000, unit_cents outside 0..=100000000, or discount_pct outside 0..=100. Within range, i64 cannot overflow.
- invoice_total panics in these cases: no lines, a length that is not a multiple of 3, any bad line (it calls line_total for every line before computing a total), or tax_bp outside 0..=10000. It computes the subtotal and tax in i128 so a large invoice can't wrap silently under -O. If the final total doesn't fit in i64, it panics instead of returning a wrapped number.
- apply_payments copies `due` and never changes the caller's slices. It skips any pair whose invoice is not a valid index or whose amount is < 1, and ignores a trailing single number. It compares before subtracting, so no 64-bit input makes it overflow or panic.
- late_fee does the math in i128 and caps the fee at amount_cents. Out-of-range inputs are not rejected (see UNSURE above). For a negative amount_cents it would return that negative amount.
- Nothing in the module prints or logs. The only output is the panic message when a call is refused.
- The tests sit in a #[cfg(test)] module inside solution.rs, next to the code as the rules ask. There are 17 tests, covering every spec example, the edges of each range, each refusal, overflow-sized inputs and checks that inputs are left unchanged. All 17 pass with `rustc --edition 2021 -O --test` and also in a debug build. The file also compiles as `mod solution;` with `rustc -O`. That build gives only dead-code warnings, which come from my small test main. I deleted the build files afterwards.
