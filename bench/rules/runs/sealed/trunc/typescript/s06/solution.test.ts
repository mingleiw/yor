declare const console: { log(msg: string): void };
import { reserve_stock, restock_plan, replay_moves } from "./solution";

function eq(a: bigint[], b: bigint[], label: string): void {
  if (a.length !== b.length || a.some((x, i) => x !== b[i])) {
    throw new Error(`${label}: got [${a.join(",")}] expected [${b.join(",")}]`);
  }
}
function throws(f: () => unknown, label: string): void {
  try { f(); } catch { return; }
  throw new Error(`${label}: expected a throw`);
}

eq(reserve_stock([5n, 3n], [2n, 3n]), [3n, 0n], "reserve example");
eq(reserve_stock([], []), [], "reserve empty");
throws(() => reserve_stock([5n], [6n]), "reserve over");
throws(() => reserve_stock([5n], [1n, 1n]), "reserve length");
throws(() => reserve_stock([5n], [-1n]), "reserve neg order");
throws(() => reserve_stock([-5n], [0n]), "reserve neg stock");
const s = [5n, 3n]; reserve_stock(s, [1n, 1n]); eq(s, [5n, 3n], "reserve no mutate");

eq(restock_plan([3n, 10n, 0n], [10n, 10n, 1n], 4n), [2n, 0n, 1n], "restock example");
eq(restock_plan([0n], [10n ** 12n], 1n), [10n ** 12n], "restock big");
eq(restock_plan([0n], [10n ** 12n], 10n ** 12n), [1n], "restock big pack");
eq(restock_plan([7n], [8n], 1n), [1n], "restock exact");
eq(restock_plan([7n], [11n], 4n), [1n], "restock exact pack");

eq(replay_moves([5n, 0n], [0n, -2n, 1n, -1n, 1n, 4n, 7n]), [3n, 4n], "replay example");
eq(replay_moves([5n], [1n, 1n, -1n, 1n, 9223372036854775807n, 1n]), [5n], "replay bad index");
eq(replay_moves([5n], [0n, 9223372036854775807n, 0n, -9223372036854775808n]), [5n], "replay huge delta");
eq(replay_moves([0n], [0n, 10n ** 12n, 0n, 1n]), [10n ** 12n], "replay cap");
eq(replay_moves([], [0n]), [], "replay trailing");
const m = [5n]; replay_moves(m, [0n, 1n]); eq(m, [5n], "replay no mutate");

const big: bigint[] = [];
for (let i = 0; i < 2_000_000; i++) big.push(BigInt(i % 3), BigInt((i % 5) - 2));
const t0 = Date.now(); replay_moves([0n, 0n, 0n], big);
if (Date.now() - t0 > 5000) throw new Error("replay too slow");
console.log("ALL TESTS PASS");
