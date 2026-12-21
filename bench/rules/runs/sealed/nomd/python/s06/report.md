FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Out-of-spec calls to reserve_stock and restock_plan (length mismatch, negative values, order > stock, values or pack outside 0..10^12 / 1..10^12) raise ValueError; the spec does not define their behaviour, so I chose to fail loudly instead of returning wrong numbers.
- replay_moves treats only 0 <= item < len(stock) as a valid index (a negative item is skipped, not Python-style indexed). It never raises, does not mutate the input list, and ignores a trailing unpaired number.
- restock_plan uses exact integer ceiling division (no floats), so large values up to 10^12 are exact.
- Checked with the three spec examples plus edge cases (negative index, upper bound 10^12, 64-bit extreme deltas, empty lists, input not mutated, ValueError on invalid reserve_stock calls). All passed. Used 4 tool calls.
