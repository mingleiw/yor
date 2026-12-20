const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;
function chk(v: unknown, what: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${what}: not a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${what}: outside 64-bit range`);
  return v;
}
export function capped_stock_value(prices: bigint[], cap: bigint, ops: bigint[]): bigint {
  if (!Array.isArray(prices) || !Array.isArray(ops)) throw new Error("arrays required");
  const K = prices.length;
  if (K < 1 || K > 9) throw new Error("K out of range");
  for (let i = 0; i < K; i++) {
    const p = chk(prices[i], "price");
    if (p < 0n || p > 1000000000n) throw new Error("price out of range");
  }
  chk(cap, "cap");
  if (cap < 1n || cap > 1000000000n) throw new Error("cap out of range");
  if (ops.length % 3 !== 0 || ops.length > 3000) throw new Error("bad ops length");
  const bk = BigInt(K);
  for (let k = 0; k < ops.length; k += 3) {
    const code = chk(ops[k], "code");
    const x = chk(ops[k + 1], "x");
    const y = chk(ops[k + 2], "y");
    if (code !== 1n && code !== 2n && code !== 3n) throw new Error("bad code");
    if (x < 0n || x >= bk) throw new Error("bad x");
    if (code === 3n) {
      if (y < 0n || y >= bk || y === x) throw new Error("bad move target");
    } else if (y < 0n) throw new Error("negative y");
  }
  const stock: bigint[] = new Array<bigint>(K).fill(0n);
  for (let k = 0; k < ops.length; k += 3) {
    const code = ops[k], x = Number(ops[k + 1]), y = ops[k + 2];
    if (code === 1n) {
      const s = stock[x] + y;
      stock[x] = s > cap ? cap : s;
    } else if (code === 2n) {
      if (stock[x] >= y) stock[x] -= y;
    } else {
      const t = Number(y);
      const room = cap - stock[t];
      const mv = stock[x] < room ? stock[x] : room;
      stock[x] -= mv;
      stock[t] += mv;
    }
  }
  let sum = 0n;
  for (let i = 0; i < K; i++) sum += stock[i] * prices[i];
  return sum;
}
