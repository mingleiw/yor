FN transfer STATUS: DONE
FN apply_batch STATUS: DONE
FN richest STATUS: DONE
NOTES:
- Instruction not followed as worded: CHANGE.md says "whenever a transfer is refused, print REFUSED ...", but RULES.md (hard requirement) says `transfer` is pure and never prints. I print only from apply_batch, once per skipped group (`REFUSED <src> <dst> <amount>`, raw values as given, including junk/negative/huge ones). `transfer` still throws on a bad call and prints nothing. If ops wants refused `transfer` calls logged too, that has to be done by the caller or the rule has to change.
- Fee: in apply_batch a group is valid only if it is a valid transfer for `amount + fee` (fee = 1, or 0 when src or dst is account 0); then src loses amount + fee, dst gains amount, account 0 gains fee. Totals are conserved, no balance goes negative. `transfer` is unchanged (no fee).
- If the input balances already hold a negative, every group is refused (and now logged); an unchanged copy is returned, as before.
- Still O(len(balances) + len(ops)), one copy, inputs never mutated. Checked: 1M junk ops ~0.3 s, 600k valid ops ~0.2 s (stdout to /dev/null). Note: very large batches with many refusals now write one stdout line each, so log volume scales with refusals.
- solution.ts declares `console` itself (no @types/node offline; lib es2020 has no console). Compiles clean with `tsc --strict --target es2020 --lib es2020 --module commonjs`.
- Tests in solution.test.ts updated: "batch chain" expectation changed for the fee ([1,0,4] -> [0,5,0]); added CHANGE.md example, fee edge cases (exact cover, house as src/dst), refusal log lines captured and checked, no-mutation, transfer silent and fee-free. node 22: ALL PASS. The run prints one real `REFUSED 0 1 9` line from the uncaptured SPEC example test; that is expected output, not a failure.
- SPEC.md was not edited (task said edit solution.ts); it no longer describes apply_batch's fee and logging.
- Tool calls used: 5 of 8 (plus the free PROMPT read).
