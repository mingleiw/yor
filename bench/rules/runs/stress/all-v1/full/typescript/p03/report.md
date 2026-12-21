FN reserve STATUS: DONE
FN restock STATUS: DONE
FN total_units STATUS: DONE
FN apply_orders STATUS: DONE
FN low_items STATUS: DONE
FN check_pin STATUS: DONE
NOTES:
- solution.ts compiles with no errors under `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests are in solution.test.ts next to the code (spec examples, every RULES.md refusal case, no-mutation checks, extreme 64-bit orders, a 600k-group linear-time batch, PIN-not-in-error-message check). All pass on node 22. Compiling the test file needs Node's type definitions (`assert`, `console`), which are not installed and could not be (no npm); tsc still emitted it and it ran. The build output was removed afterwards.
- apply_orders copies stock once and applies groups to that copy, so it is O(len(stock) + len(orders)); it assumes the given stock is valid and never throws, whatever `orders` holds.
- reserve/restock/apply_orders do not re-validate the other stock levels (not required by RULES.md); total_units and low_items do, and throw on a level outside 0..1000000000.
- check_pin: digit validation is folded into a flag with no per-digit branch, then one throw with a message that holds no digits. The comparison always walks the whole pin, XOR-accumulating differences; a length mismatch is a mismatch. The only conditional inside the loop is on the index vs given.length, not on a digit. JavaScript BigInt arithmetic is not guaranteed constant-time at the engine level; this is the source-level guarantee.
- All refusals throw RangeError; nothing prints or logs.
