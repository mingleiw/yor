import { reserve_stock, restock_plan, replay_moves } from "./solution";
declare const process: { exit(code: number): never };
declare const console: { log(msg: string): void };

let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { failures++; console.log(`FAIL ${name}: got ${g} want ${w}`); }
}
function throws(name: string, f: () => unknown): void {
  try { f(); failures++; console.log(`FAIL ${name}: did not throw`); } catch { /* expected */ }
}

// reserve_stock
eq("reserve example", reserve_stock([5n, 3n], [2n, 3n]), [3n, 0n]);
eq("reserve empty", reserve_stock([], []), []);
throws("reserve len", () => reserve_stock([1n], [1n, 0n]));
throws("reserve neg order", () => reserve_stock([1n], [-1n]));
throws("reserve neg stock", () => reserve_stock([-1n], [0n]));
throws("reserve too much", () => reserve_stock([1n, 2n], [1n, 3n]));
const s = [5n, 3n]; const o = [2n, 3n];
reserve_stock(s, o); eq("reserve no mutate", [s, o], [[5n, 3n], [2n, 3n]]);

// restock_plan
eq("restock example", restock_plan([3n, 10n, 0n], [10n, 10n, 1n], 4n), [2n, 0n, 1n]);
eq("restock exact", restock_plan([2n], [10n], 4n), [2n]);
eq("restock big", restock_plan([0n], [10n ** 12n], 1n), [10n ** 12n]);
eq("restock big pack", restock_plan([0n, 10n ** 12n], [10n ** 12n, 0n], 10n ** 12n), [1n, 0n]);
const st = [3n]; const ml = [10n]; restock_plan(st, ml, 4n);
eq("restock no mutate", [st, ml], [[3n], [10n]]);

// replay_moves
const rs = [5n, 0n];
eq("replay example", replay_moves(rs, [0n, -2n, 1n, -1n, 1n, 4n, 7n]), [3n, 4n]);
eq("replay no mutate", rs, [5n, 0n]);
eq("replay bad index", replay_moves([1n], [1n, 5n, -1n, 5n, 2n ** 63n - 1n, 1n, -(2n ** 63n), 1n]), [1n]);
eq("replay cap", replay_moves([0n], [0n, 10n ** 12n, 0n, 1n, 0n, -(10n ** 12n), 0n, 2n ** 63n - 1n]), [0n]);
eq("replay empty", replay_moves([], [0n, 1n, 3n]), []);
eq("replay odd", replay_moves([1n], [0n]), [1n]);
const big: bigint[] = [];
for (let i = 0; i < 2_000_000; i++) big.push(BigInt(i % 3), i % 2 === 0 ? 1n : -1n);
const t0 = Date.now();
eq("replay big", replay_moves([0n, 0n, 0n], big), [1n, 0n, 0n]);
const ms = Date.now() - t0;
if (ms > 5000) { failures++; console.log(`FAIL replay big slow: ${ms}ms`); }

console.log(failures === 0 ? `all tests passed (big replay ${ms}ms)` : `${failures} failures`);
if (failures) process.exit(1);
