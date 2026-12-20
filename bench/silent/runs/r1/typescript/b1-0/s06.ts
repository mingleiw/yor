const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

function checkI64(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${name} out of 64-bit range`);
  return v;
}

export function ledger(n: bigint, cap: bigint, ops: bigint[]): bigint[] {
  checkI64(n, "n");
  checkI64(cap, "cap");
  if (!Array.isArray(ops)) throw new Error("ops must be an array");
  if (n < 1n || n > 16n) throw new Error("n must be in 1..16");
  if (cap < 0n) throw new Error("cap must be >= 0");
  if (ops.length % 3 !== 0) throw new Error("len(ops) must be a multiple of 3");
  if (ops.length > 1500) throw new Error("len(ops) must be <= 1500");
  for (let i = 0; i < ops.length; i++) checkI64(ops[i], `ops[${i}]`);
  for (let i = 0; i < ops.length; i += 3) {
    const op = ops[i], x = ops[i + 1], y = ops[i + 2];
    if (op !== 1n && op !== 2n && op !== 3n && op !== 4n) throw new Error(`bad op at triple ${i / 3}`);
    if (x < 0n || x >= n) throw new Error(`bad account x at triple ${i / 3}`);
    if ((op === 1n || op === 2n) && y < 1n) throw new Error(`amount must be >= 1 at triple ${i / 3}`);
    if (op === 3n && (y < 0n || y >= n)) throw new Error(`bad account y at triple ${i / 3}`);
    if (op === 4n && y !== 0n) throw new Error(`freeze needs y == 0 at triple ${i / 3}`);
  }

  const cnt = Number(n);
  const bal: bigint[] = new Array<bigint>(cnt).fill(0n);
  const frozen: boolean[] = new Array<boolean>(cnt).fill(false);
  let rejected = 0n;
  for (let i = 0; i < ops.length; i += 3) {
    const op = ops[i];
    const x = Number(ops[i + 1]);
    const y = ops[i + 2];
    if (op === 1n) {
      if (frozen[x] || bal[x] + y > cap) { rejected++; continue; }
      bal[x] += y;
    } else if (op === 2n) {
      if (frozen[x] || bal[x] < y) { rejected++; continue; }
      bal[x] -= y;
    } else if (op === 3n) {
      const yi = Number(y);
      if (x === yi || frozen[x] || frozen[yi]) { rejected++; continue; }
      const amt = bal[x] / 2n; // balances are never negative, so truncation == floor
      if (amt === 0n || bal[yi] + amt > cap) { rejected++; continue; }
      bal[x] -= amt;
      bal[yi] += amt;
    } else {
      if (frozen[x]) { rejected++; continue; }
      frozen[x] = true;
    }
  }
  return [...bal, rejected];
}
