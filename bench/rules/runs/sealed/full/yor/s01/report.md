FN line_total STATUS: DONE
FN invoice_total STATUS: DONE
FN apply_payments STATUS: DONE
FN late_fee STATUS: DONE
NOTES:
- Implemented all four bodies in solution.yor; no contract, effect, claim or lock line was changed (locked project rules kept as written).
- `yorc next solution.yor --allow-tested`: final status FIX, not DONE. line_total, apply_payments and late_fee are TESTED; good_line is DEFINITION; invoice_total is WEAK: only 64 of 5000 random inputs met its locked requires (the `forall g: good_line(lines, g)` rule is hard to sample at random). This is about test sampling, not a wrong result. Fixing it would mean rewriting the locked requires, which only the rule's owner may do, so I left it alone.
- To make up for the WEAK verdict, I checked each function with `yorc call --cases` against a Python reference written from SPEC.md, with all contracts checked. The inputs were the spec examples, boundary values (qty 1 and 100000, unit 0 and 1e8, discount 0 and 100, tax 0 and 10000, amount up to 1e12, days 0/7/8/3650), about 300 random valid inputs per function, payments holding any 64-bit integers (negative, out-of-range, trailing single), and invalid inputs that must be refused. Result: 0 mismatches. Every invalid input was refused by a requires.
- Arithmetic uses unbounded `int`, and every operand of / is >= 0, so Euclidean division equals the spec's floor division.
- Deviation: the reference/generator script was written to /tmp/s01gen/gen.py (outside the module folder) so that the folder would hold only the deliverables. It is a test helper only.
- Used 4 tool calls of the 10 allowed.
