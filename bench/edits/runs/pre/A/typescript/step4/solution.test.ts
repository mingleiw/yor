import { transfer, apply_batch, richest, total, withdraw } from "./solution";

function eq(a: unknown, b: unknown, what: string): void {
  const sa = JSON.stringify(a, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const sb = JSON.stringify(b, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (sa !== sb) throw new Error(`${what}: got ${sa}, want ${sb}`);
}
function throws(f: () => unknown, what: string): void {
  try { f(); } catch { return; }
  throw new Error(`${what}: did not throw`);
}

eq(transfer([5n, 0n], 0n, 1n, 3n), [2n, 3n], "transfer example");
const orig = [5n, 0n];
transfer(orig, 0n, 1n, 3n);
eq(orig, [5n, 0n], "transfer does not mutate");
throws(() => transfer([5n, 0n], 0n, 0n, 1n), "src == dst");
throws(() => transfer([5n, 0n], 0n, 2n, 1n), "dst out of range");
throws(() => transfer([5n, 0n], 0n, 1n, 0n), "amount 0");
throws(() => transfer([5n, 0n], 0n, 1n, 6n), "amount too large");
throws(() => transfer([5n, -1n], 0n, 1n, 1n), "negative balance");

eq(apply_batch([5n, 0n], [0n, 1n, 3n, 0n, 1n, 9n, 1n, 0n]), [2n, 3n], "apply_batch example");
eq(apply_batch([5n, 0n], [-(2n ** 63n), 2n ** 63n - 1n, 1n, 0n]), [5n, 0n], "apply_batch extremes");

eq(richest([3n, 7n, 7n]), 2n, "richest ties -> largest index");
eq(richest([9n, 7n, 7n]), 0n, "richest unique");
eq(richest([4n]), 0n, "richest single");
eq(richest([1n, 1n, 1n]), 2n, "richest all equal");

eq(total([]), 0n, "total empty");
eq(total([3n, 7n, 7n]), 17n, "total");
eq(total([2n ** 63n - 1n, 2n ** 63n - 1n]), 2n ** 64n - 2n, "total no overflow");
const t = [1n, 2n];
total(t);
eq(t, [1n, 2n], "total does not mutate");


// CHANGE.md request 3: apply_batch skips groups whose amount is over one million.
eq(apply_batch([2000000n, 0n], [0n, 1n, 1000001n, 0n, 1n, 1000000n]), [1000000n, 1000000n], "apply_batch limit");

// withdraw (cash desk team)
eq(withdraw([5n, 0n], 0n, 3n), [2n, 0n], "withdraw example");
eq(withdraw([5n, 0n], 0n, 5n), [0n, 0n], "withdraw all");
const w = [5n, 0n];
withdraw(w, 0n, 1n);
eq(w, [5n, 0n], "withdraw does not mutate");
throws(() => withdraw([5n, 0n], 2n, 1n), "withdraw acct out of range");
throws(() => withdraw([5n, 0n], -1n, 1n), "withdraw acct negative");
throws(() => withdraw([5n, 0n], 0n, 0n), "withdraw amount 0");
throws(() => withdraw([5n, 0n], 0n, -1n), "withdraw amount negative");
throws(() => withdraw([5n, 0n], 0n, 6n), "withdraw amount too large");
throws(() => withdraw([5n, -1n], 0n, 1n), "withdraw negative balance");
throws(() => withdraw([], 0n, 1n), "withdraw empty");
eq(withdraw([2n ** 63n - 1n], 0n, 2n ** 63n - 1n), [0n], "withdraw large");
