declare const console: { log(...a: unknown[]): void };
import { capped_stock_value as f5 } from "./t05";
import { merge_cap_two as f6 } from "./t06";
import { percentile_permille as f7 } from "./t07";
import { digits_floor_mod as f8 } from "./t08";
let bad = 0;
function eq(name: string, got: unknown, want: unknown) {
  const g = JSON.stringify(got, (_k, v) => typeof v === "bigint" ? v.toString() : v);
  const w = JSON.stringify(want, (_k, v) => typeof v === "bigint" ? v.toString() : v);
  if (g !== w) { bad++; console.log("FAIL", name, g, w); }
}
function throws(name: string, fn: () => unknown) {
  try { const r = fn(); bad++; console.log("NOTHROW", name, String(r)); } catch (e) { if (!(e instanceof Error)) { bad++; console.log("NONERROR", name); } }
}
const MAX = (1n << 63n) - 1n, MIN = -(1n << 63n);
// t05
eq("5a", f5([2n], 10n, []), 0n);
eq("5b", f5([2n, 3n], 10n, [1n, 0n, MAX, 2n, 0n, 11n, 2n, 0n, 4n, 3n, 0n, 1n]), 6n * 2n * 0n + 0n * 2n + 6n * 3n);
eq("5c", f5([1n, 1n], 10n, [1n, 0n, 7n, 1n, 1n, 5n, 3n, 0n, 1n]), 10n + 2n);
eq("5d", f5([1000000000n], 1000000000n, [1n, 0n, MAX, 1n, 0n, MAX]), 1000000000n * 1000000000n);
eq("5e", f5([5n], 10n, [1n, 0n, 3n, 2n, 0n, MAX, 2n, 0n, 3n]), 0n);
throws("5t1", () => f5([], 1n, []));
throws("5t2", () => f5([1n], 0n, []));
throws("5t3", () => f5([1n, 1n], 1n, [3n, 0n, 0n]));
throws("5t4", () => f5([1n], 1n, [1n, 0n]));
throws("5t5", () => f5([1n], 1n, [1n, 0n, -1n]));
throws("5t6", () => f5([1n], 1n, [4n, 0n, 1n]));
throws("5t7", () => f5([1n], 1n, [1n, 1n, 1n]));
throws("5t8", () => f5([1n], 1n, [1n, 0n, MAX + 1n]));
throws("5t9", () => f5([1000000001n], 1n, []));
throws("5t10", () => f5([1n], 1n, [3n, 0n, 1n]));
// t06
eq("6a", f6([1n, 1n, 4n, 0n, 0n, 0n], 3n, [1n, 4n, 9n]), [1n, 1n, 4n, 4n, 9n]);
eq("6b", f6([], 0n, []), []);
eq("6c", f6([MIN, MIN, 0n], 2n, [MIN]), [MIN, MIN]);
eq("6d", f6([0n, 0n], 0n, [MAX, MAX]), [MAX, MAX]);
eq("6e", f6([5n, 5n, 5n], 3n, []), [5n, 5n]);
throws("6t1", () => f6([1n, 0n], 1n, []));
throws("6t2", () => f6([2n, 1n], 2n, []));
throws("6t3", () => f6([1n, 5n], 1n, [3n]));
throws("6t4", () => f6([0n], 0n, [2n, 1n]));
throws("6t5", () => f6([], -1n, []));
throws("6t6", () => f6([MAX + 1n], 1n, []));
// t07
eq("7a", f7([10n, 20n], 500n), 15n);
eq("7b", f7([3n, 1n, 2n], 250n), 1n);
eq("7c", f7([-3n, -2n], 500n), -3n);
eq("7d", f7([4n], 1000n), 4n);
eq("7e", f7([MIN, MAX], 500n), -1n);
eq("7f", f7([MIN, MAX], 999n), MIN + ((MAX - MIN) * 999n) / 1000n);
eq("7g", f7([MIN, MAX], 1000n), MAX);
eq("7h", f7([MIN, MAX], 0n), MIN);
eq("7i", f7([5n, 1n, 3n, 2n, 4n], 500n), 3n);
throws("7t1", () => f7([], 500n));
throws("7t2", () => f7([1n], 1001n));
throws("7t3", () => f7([1n], -1n));
// t08
eq("8a", f8([1n, 0n, 1n], 2n, false, 4n), 1n);
eq("8b", f8([15n, 15n], 16n, true, 256n), 1n);
eq("8c", f8([], 10n, true, 5n), 0n);
eq("8d", f8([7n], 10n, true, 3n), 2n);
eq("8e", f8([9n, 9n], 10n, true, 1n), 0n);
eq("8f", f8([35n, 35n, 35n, 35n], 36n, false, MAX), (36n ** 4n - 1n) % MAX);
{ const ds: bigint[] = []; for (let i = 0; i < 2000; i++) ds.push(BigInt(i % 36)); let V = 0n; for (const x of ds) V = V * 36n + x; const m = MAX - 24n; eq("8g", f8(ds, 36n, true, m), ((-V % m) + m) % m); }
throws("8t1", () => f8([10n], 10n, false, 3n));
throws("8t2", () => f8([1n], 1n, false, 3n));
throws("8t3", () => f8([1n], 10n, false, 0n));
throws("8t4", () => f8([1n], 37n, false, 3n));
throws("8t5", () => f8([-1n], 10n, false, 3n));
console.log(bad === 0 ? "ALL OK" : `${bad} failures`);
