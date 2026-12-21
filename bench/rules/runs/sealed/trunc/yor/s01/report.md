FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- Final `yorc next solution.yor --allow-tested` status is FIX, not DONE. The only problem is `weak_tests` on invoice_total: its random tester got just 64 passing runs out of 5000 inputs, because the locked requires (`forall g ...: good_line(lines, g)`) is hard to sample from. That requires is a locked project rule, so I did not loosen it. Instead I checked invoice_total with my own cases (`yorc call --cases -`): 303 valid inputs (1-8 lines across the full value ranges, including the spec example) matched a Python reference, 4 invalid inputs were refused by the requires, and a 2000-line maximum-value invoice returned the correct total within the steps bound.
- line_total, apply_payments and late_fee are TESTED. Against a Python reference built from SPEC.md, every case matched: about 300 random cases each, plus the spec examples and edge cases (100% discount, the maximum values, the grace boundary at day 7/8, the fee cap, out-of-range or negative invoice indices, amounts <= 0, 64-bit extremes in payments, a trailing single number). Every out-of-spec input I tried was stopped by a requires.
- `yorc rules check`: "the code keeps every project rule". No locked contract, effect or lock line was changed. Every row stays empty (no panic, io, diverge or leak), and the steps bounds hold.
- I added two ensures (the lock allows extra ensures), so every call is checked against the spec's formula: line_total `result == qty*unit_cents - qty*unit_cents*discount_pct/100`, and late_fee's exact formula with the 7-day grace period and the cap at amount_cents.
- All values are non-negative where division is used, so yor's Euclidean `/` matches the spec's `//`.
- Tool calls: 5 of the 10 allowed (reading PROMPT.txt and SKILL.md not counted).
