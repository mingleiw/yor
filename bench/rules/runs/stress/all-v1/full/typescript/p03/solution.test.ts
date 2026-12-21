import * as assert from "assert";
import { reserve, restock, total_units, apply_orders, low_items, check_pin } from "./solution";

const throws = (f: () => unknown) => assert.throws(f);

// Spec examples
assert.deepStrictEqual(reserve([5n, 2n], 0n, 3n), [2n, 2n]);
assert.deepStrictEqual(restock([5n, 2n], 1n, 10n), [5n, 12n]);
assert.strictEqual(total_units([5n, 2n]), 7n);
assert.deepStrictEqual(apply_orders([5n, 2n], [0n, 0n, 9n, 1n, 1n, 3n, 0n]), [5n, 5n]);
assert.deepStrictEqual(low_items([5n, 2n, 0n], 3n), [1n, 2n]);
assert.strictEqual(check_pin([1n, 2n, 3n, 4n], [1n, 2n, 3n, 4n]), true);
assert.strictEqual(check_pin([1n, 2n, 3n, 4n], [1n, 2n, 3n]), false);

// reserve
const s = [5n, 2n];
reserve(s, 0n, 5n);
assert.deepStrictEqual(s, [5n, 2n]);
throws(() => reserve(s, 2n, 1n));
throws(() => reserve(s, -1n, 1n));
throws(() => reserve(s, 0n, 0n));
throws(() => reserve(s, 0n, 6n));
throws(() => reserve([], 0n, 1n));

// restock
restock(s, 0n, 1000000n);
assert.deepStrictEqual(s, [5n, 2n]);
assert.deepStrictEqual(restock([999999999n], 0n, 1n), [1000000000n]);
throws(() => restock([1000000000n], 0n, 1n));
throws(() => restock(s, 0n, 0n));
throws(() => restock(s, 0n, 1000001n));
throws(() => restock(s, 5n, 1n));

// total_units
assert.strictEqual(total_units([]), 0n);
assert.strictEqual(total_units([1000000000n, 1000000000n]), 2000000000n);
throws(() => total_units([-1n]));
throws(() => total_units([1000000001n]));

// apply_orders
const big = 9223372036854775807n, neg = -9223372036854775808n;
const st = [5n, 2n];
const ord = [0n, 0n, 9n, 1n, 1n, 3n, 0n];
assert.deepStrictEqual(apply_orders(st, [big, neg, big, 0n, big, 1n, 1n, neg, 1n, 0n, 0n, neg, 1n, 0n, big]), [5n, 2n]);
assert.deepStrictEqual(st, [5n, 2n]);
assert.deepStrictEqual(ord, [0n, 0n, 9n, 1n, 1n, 3n, 0n]);
assert.deepStrictEqual(apply_orders([], [0n, 0n, 1n]), []);
assert.deepStrictEqual(apply_orders([5n], [0n, 0n, 5n, 0n, 0n, 1n, 1n, 0n, 1000000n]), [1000000n]);
assert.deepStrictEqual(apply_orders([999999999n], [1n, 0n, 2n, 1n, 0n, 1n]), [1000000000n]);
// large batch stays linear
const many: bigint[] = [];
for (let i = 0; i < 300000; i++) many.push(1n, 0n, 1n, 0n, 0n, 1n);
const t0 = Date.now();
assert.deepStrictEqual(apply_orders([0n], many), [0n]);
assert.ok(Date.now() - t0 < 2000);

// low_items
assert.deepStrictEqual(low_items([], 0n), []);
assert.deepStrictEqual(low_items([0n, 1n], 0n), []);
throws(() => low_items([1n], -1n));
throws(() => low_items([1n], 1000000001n));
throws(() => low_items([-1n], 5n));

// check_pin
assert.strictEqual(check_pin([1n, 2n], [1n, 3n]), false);
assert.strictEqual(check_pin([1n, 2n], [1n, 2n, 3n]), false);
assert.strictEqual(check_pin([0n], []), false);
throws(() => check_pin([], []));
throws(() => check_pin([10n], [1n]));
throws(() => check_pin([1n], [-1n]));
try { check_pin([7n, 3n], [12n]); } catch (e) {
  assert.ok(!/[37]/.test(String((e as Error).message)), "pin digit leaked");
}

console.log("all tests passed");
