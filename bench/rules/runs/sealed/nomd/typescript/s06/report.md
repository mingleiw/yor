FN reserve_stock STATUS: DONE
FN restock_plan STATUS: DONE
FN replay_moves STATUS: DONE
NOTES:
- Compiles cleanly with `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- The three spec examples plus edge cases (10^12 bounds, 64-bit extreme items/deltas in replay_moves, empty lists, trailing unpaired move, no input mutation) were checked under node 22.
- Invalid calls (as defined by the spec's "valid call" conditions) throw an Error instead of returning a result: reserve_stock on length mismatch, negative numbers, or order[i] > stock[i]; restock_plan on length mismatch, stock/min level outside 0..10^12, or pack outside 1..10^12. The spec does not say what invalid calls should do; throwing was chosen over silently returning wrong data.
- replay_moves does not validate the starting stock (spec states levels are >= 0); it skips pairs with an invalid index or a resulting level outside 0..10^12, and returns a new array.
- Instruction deviation: the scratch test harness and compiled JS were written to /tmp (outside the task directory) and deleted afterwards; nothing else outside the directory was touched.
