FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- solution.ts compiles cleanly under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts (next to the code, per RULES.md); they cover the SPEC examples, every throw case in RULES.md, no-mutation of inputs, extreme 64-bit values in apply_orders, a 9M-element orders batch for linear time, and that check_pin errors carry no digits. All pass on node 22 (compiled to a temporary build/ dir, then removed).
- check_pin: validates all digits of pin and given first (throws without revealing digits), returns false early only on a length mismatch (length is not a PIN digit), then XOR-accumulates over every position with no branch on digit values. JS BigInt ops are not guaranteed constant-time at the engine level; within the language this is the best available.
- reserve/restock do not re-validate other stock levels (not required by RULES.md); apply_orders never throws and skips invalid groups silently.
- All rules followed; none deliberately skipped. Used 3 tool calls (plus the free PROMPT read).
