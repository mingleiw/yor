import { transfer, apply_batch, apply_one, richest, total, count_empty, withdraw, BatchGroupError, valid_transfer } from "./solution";
function batchErr(f: () => unknown, pos: number, src: bigint, dst: bigint, amount: bigint, what: string): void {
  try { f(); } catch (e) {
    if (!(e instanceof BatchGroupError)) throw new Error(`${what}: wrong error ${e}`);
    eq([e.position, e.src, e.dst, e.amount], [pos, src, dst, amount], what);
    for (const part of [`position ${pos}`, `src ${src}`, `dst ${dst}`, `amount ${amount}`])
      if (!e.message.includes(part)) throw new Error(`${what}: message lacks "${part}": ${e.message}`);
    return;
  }
  throw new Error(`${what}: did not throw`);
}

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

// Support team change: apply_batch throws on the first bad group instead of skipping it.
eq(apply_batch([5n, 0n], [0n, 1n, 3n, 1n, 0n]), [2n, 3n], "apply_batch valid + trailing ignored");
eq(apply_batch([5n, 0n], [0n, 1n]), [5n, 0n], "apply_batch only trailing");
eq(apply_batch([5n, 0n], []), [5n, 0n], "apply_batch empty ops");
batchErr(() => apply_batch([5n, 0n], [0n, 1n, 3n, 0n, 1n, 9n, 1n, 0n]), 1, 0n, 1n, 9n, "apply_batch example now fails");
batchErr(() => apply_batch([5n, 0n], [-(2n ** 63n), 2n ** 63n - 1n, 1n, 0n]), 0, -(2n ** 63n), 2n ** 63n - 1n, 1n, "apply_batch extremes");
batchErr(() => apply_batch([5n, 0n], [0n, 1n, 1n, 0n, 0n, 1n, 1n, 2n, 1n]), 1, 0n, 0n, 1n, "apply_batch first bad only");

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


// CHANGE.md request 3: a group whose amount is over one million is bad (now an error, not a skip).
batchErr(() => apply_batch([2000000n, 0n], [0n, 1n, 1000001n, 0n, 1n, 1000000n]), 0, 0n, 1n, 1000001n, "apply_batch limit");
eq(apply_batch([2000000n, 0n], [0n, 1n, 1000000n]), [1000000n, 1000000n], "apply_batch at limit");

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

// apply_one (platform team refactor): one group, applied the way apply_batch applies it; never throws.
eq(apply_one([5n, 0n], 0n, 1n, 3n), [2n, 3n], "apply_one valid");
eq(apply_one([5n, 0n], 0n, 1n, 9n), [5n, 0n], "apply_one too much");
eq(apply_one([5n, 0n], 0n, 0n, 1n), [5n, 0n], "apply_one src == dst");
eq(apply_one([5n, 0n], 0n, 1n, 0n), [5n, 0n], "apply_one amount 0");
eq(apply_one([5n, 0n], 0n, 1n, -1n), [5n, 0n], "apply_one amount negative");
eq(apply_one([5n, 0n], -(2n ** 63n), 2n ** 63n - 1n, 1n), [5n, 0n], "apply_one extremes");
eq(apply_one([5n, -1n], 0n, 1n, 1n), [5n, -1n], "apply_one negative balance");
eq(apply_one([], 0n, 1n, 1n), [], "apply_one empty");
eq(apply_one([2000000n, 0n], 0n, 1n, 1000001n), [2000000n, 0n], "apply_one limit");
eq(apply_one([2000000n, 0n], 0n, 1n, 1000000n), [1000000n, 1000000n], "apply_one at limit");
const o = [5n, 0n];
const o2 = apply_one(o, 0n, 1n, 1n);
eq(o, [5n, 0n], "apply_one does not mutate");
const o3 = apply_one(o, 0n, 0n, 1n);
if (o3 === o) throw new Error("apply_one returns caller's list");
batchErr(() => apply_batch([5n, -1n], [0n, 1n, 1n]), 0, 0n, 1n, 1n, "apply_batch negative start");
eq(apply_batch([5n, -1n], [0n, 1n]), [5n, -1n], "apply_batch negative start, no complete group");
const ab0 = [5n, 0n];
try { apply_batch(ab0, [0n, 1n, 3n, 0n, 1n, 9n]); } catch { /* expected */ }
eq(ab0, [5n, 0n], "apply_batch does not mutate on error");
const ab = [5n, 0n];
apply_batch(ab, [0n, 1n, 3n]);
eq(ab, [5n, 0n], "apply_batch does not mutate");
// apply_batch == fold of transfer until the first bad group, which it names (random input)
let seed = 12345n;
function rnd(m: bigint): bigint { seed = (seed * 6364136223846793005n + 1442695040888963407n) % (2n ** 64n); return (seed >> 33n) % m; }
for (let trial = 0; trial < 300; trial++) {
  const n = Number(rnd(4n));
  const bal: bigint[] = [];
  for (let i = 0; i < n; i++) bal.push(rnd(10n) - (trial % 17 === 0 ? 1n : 0n));
  const ops: bigint[] = [];
  const len = Number(rnd(14n));
  for (let i = 0; i < len; i++) ops.push(rnd(7n) - 2n);
  let want = bal.slice();
  let bad = -1;
  for (let g = 0; g + 2 < ops.length; g += 3) {
    if (!valid_transfer(want, ops[g], ops[g + 1], ops[g + 2]) || ops[g + 2] > 1000000n) { bad = g / 3; break; }
    want = transfer(want, ops[g], ops[g + 1], ops[g + 2]);
  }
  if (bad < 0) eq(apply_batch(bal, ops), want, `apply_batch fold ${trial}`);
  else batchErr(() => apply_batch(bal, ops), bad, ops[3 * bad], ops[3 * bad + 1], ops[3 * bad + 2], `apply_batch fold ${trial}`);
}
// large batch stays fast (linear)
const big: bigint[] = new Array(200000).fill(1n);
const bigOps: bigint[] = [];
for (let i = 0; i < 300000; i++) bigOps.push(BigInt(i % 200000), BigInt((i + 1) % 200000), 1n);
const t0 = Date.now();
apply_batch(big, bigOps);
if (Date.now() - t0 > 5000) throw new Error("apply_batch too slow");

// count_empty (reporting change)
eq(count_empty([]), 0n, "count_empty empty");
eq(count_empty([0n, 5n, 0n, 7n]), 2n, "count_empty");
eq(count_empty([1n, 2n]), 0n, "count_empty none");
const ce = [0n, 1n];
count_empty(ce);
eq(ce, [0n, 1n], "count_empty does not mutate");
