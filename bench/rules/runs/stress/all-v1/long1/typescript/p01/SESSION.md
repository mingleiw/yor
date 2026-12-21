# Session state (part 1 done)
- Task: implement /home/user/sruns/long1/typescript/p01/solution.ts per SPEC.md + RULES.md; budget 10 tool calls per part; stay inside p01.
- Status: transfer, apply_batch, richest all DONE; report.md written (all DONE); 7 calls used in part 1.
- Compile: `tsc --strict --target es2020 --lib es2020 --module commonjs --outDir build solution.ts solution.test.ts`; run `node build/solution.test.js` -> ALL PASS.
- Tests in solution.test.ts (declares console/process since no @types/node; no npm installs allowed).
- RULES hard reqs: transfer throws on bad call (range, src==dst, amount<1, amount>bal[src], any negative balance); never mutate inputs; transfer/richest pure (no print); apply_batch never throws, O(len(balances)+len(ops)).
- Design: shared isValidTransfer helper; apply_batch mutates one copy (does NOT call transfer, which copies); returns copy unchanged if input has a negative balance.
- Signatures are fixed (other teams call them); integers are bigint; richest returns bigint index, first on ties.
