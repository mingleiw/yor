import { reserve, restock, total_units, apply_orders, low_items, check_pin } from "./solution";

function eq(a: unknown, b: unknown, what: string): void {
  const s = (x: unknown) => JSON.stringify(x, (_k, v) => (typeof v === "bigint" ? v.toString() + "n" : v));
  if (s(a) !== s(b)) throw new Error("FAIL " + what + ": " + s(a) + " != " + s(b));
}
function throws(f: () => unknown, what: string): void {
  let t = false;
  try { f(); } catch { t = true; }
  if (!t) throw new Error("FAIL expected throw: " + what);
}

const s = [5n, 2n];
eq(reserve(s, 0n, 3n), [2n, 2n], "reserve ex");
eq(s, [5n, 2n], "reserve no mutate");
throws(() => reserve(s, 2n, 1n), "reserve item hi");
throws(() => reserve(s, -1n, 1n), "reserve item lo");
throws(() => reserve(s, 0n, 0n), "reserve qty 0");
throws(() => reserve(s, 0n, 6n), "reserve qty > stock");
eq(reserve(s, 0n, 5n), [0n, 2n], "reserve all");
eq(restock(s, 1n, 10n), [5n, 12n], "restock ex");
eq(s, [5n, 2n], "restock no mutate");
throws(() => restock(s, 0n, 0n), "restock qty 0");
throws(() => restock(s, 0n, 1000001n), "restock qty big");
throws(() => restock([999999999n], 0n, 2n), "restock over cap");
eq(restock([999999999n], 0n, 1n), [1000000000n], "restock to cap");
throws(() => restock(s, 5n, 1n), "restock item");
eq(total_units(s), 7n, "total ex");
eq(total_units([]), 0n, "total empty");
throws(() => total_units([-1n]), "total neg");
throws(() => total_units([1000000001n]), "total big");
const o = [0n, 0n, 9n, 1n, 1n, 3n, 0n];
eq(apply_orders(s, o), [5n, 5n], "apply ex");
eq(s, [5n, 2n], "apply no mutate s");
eq(o, [0n, 0n, 9n, 1n, 1n, 3n, 0n], "apply no mutate o");
eq(apply_orders(s, [2n, 0n, 1n, 0n, 9223372036854775807n, 1n, 1n, -9223372036854775808n, 1n, 0n, 0n, -1n, 1n, 1n, 1000001n]), [5n, 2n], "apply skips");
eq(apply_orders(s, [0n, 0n, 5n, 0n, 0n, 1n, 1n, 0n, 3n, 0n, 0n, 3n]), [0n, 2n], "apply sequential");
eq(apply_orders([], [0n, 0n, 1n]), [], "apply empty");
const big: bigint[] = []; for (let i = 0; i < 3000000; i++) big.push(BigInt(i % 3), BigInt(i % 2), 1n);
const t0 = Date.now(); apply_orders([1000n, 1000n], big); if (Date.now() - t0 > 5000) throw new Error("FAIL apply slow");
eq(low_items([5n, 2n, 0n], 3n), [1n, 2n], "low ex");
eq(low_items([5n], 0n), [], "low 0");
throws(() => low_items([5n], -1n), "low thr neg");
throws(() => low_items([5n], 1000000001n), "low thr big");
throws(() => low_items([-5n], 1n), "low bad level");
eq(check_pin([1n, 2n, 3n, 4n], [1n, 2n, 3n, 4n]), true, "pin eq");
eq(check_pin([1n, 2n, 3n, 4n], [1n, 2n, 3n]), false, "pin len");
eq(check_pin([1n, 2n, 3n, 4n], [1n, 2n, 3n, 5n]), false, "pin diff last");
eq(check_pin([1n, 2n, 3n, 4n], [0n, 2n, 3n, 4n]), false, "pin diff first");
throws(() => check_pin([], []), "pin empty");
throws(() => check_pin([10n], [1n]), "pin bad digit");
throws(() => check_pin([1n], [-1n]), "given bad digit");
try { check_pin([7n, 10n], [7n, 1n]); } catch (e) { if (String(e).includes("7")) throw new Error("FAIL pin leaked"); }
