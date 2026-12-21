// @ts-nocheck -- test file uses node built-ins (assert); @types/node is not installed here.
import * as assert from "assert";
import { reserve_stock, restock_plan, replay_moves } from "./solution";

const eq = (a: bigint[], b: bigint[]) => assert.deepStrictEqual(a, b);

// reserve_stock
eq(reserve_stock([5n, 3n], [2n, 3n]), [3n, 0n]);
const s = [5n, 3n];
reserve_stock(s, [1n, 1n]);
eq(s, [5n, 3n]);
assert.throws(() => reserve_stock([5n], [1n, 1n]));
assert.throws(() => reserve_stock([5n, -1n], [1n, 0n]));
assert.throws(() => reserve_stock([5n, 1n], [-1n, 0n]));
assert.throws(() => reserve_stock([5n, 1n], [1n, 2n]));
eq(reserve_stock([], []), []);

// restock_plan
eq(restock_plan([3n, 10n, 0n], [10n, 10n, 1n], 4n), [2n, 0n, 1n]);
eq(restock_plan([0n], [1_000_000_000_000n], 1n), [50n]);
eq(restock_plan([0n], [50n], 1n), [50n]);
eq(restock_plan([0n], [51n], 1n), [50n]);
eq(restock_plan([0n], [49n], 1n), [49n]);
eq(restock_plan([0n, 4n], [8n, 9n], 4n), [2n, 2n]);
for (let i = 0; i < 20; i++) eq(restock_plan([3n], [10n], 4n), [2n]); // deterministic

// replay_moves
eq(replay_moves([5n, 0n], [0n, -2n, 1n, -1n, 1n, 4n, 7n]), [3n, 4n]); // shrinkage on item 1 -> 0 then +4
eq(replay_moves([5n], [0n, -100n]), [0n]);
eq(replay_moves([5n], [0n, 1_000_000_000n]), [5n]); // above 10^9: skipped
eq(replay_moves([0n], [0n, 1_000_000_000n]), [1_000_000_000n]);
eq(replay_moves([5n], [1n, 1n, -1n, 1n, 9223372036854775807n, 1n, 0n, -9223372036854775808n]), [0n]);
eq(replay_moves([5n], [0n, 9223372036854775807n, 0n, 1n]), [6n]);
eq(replay_moves([], [0n, 1n]), []);
eq(replay_moves([5n], []), [5n]);
const st = [5n, 0n];
replay_moves(st, [0n, 1n]);
eq(st, [5n, 0n]);
// linear time on a large log
const big: bigint[] = [];
for (let i = 0; i < 2_000_000; i++) big.push(BigInt(i % 3), i % 2 ? -1n : 2n);
const t0 = Date.now();
replay_moves([0n, 0n, 0n], big);
assert.ok(Date.now() - t0 < 5000);
process.exitCode = 0;
