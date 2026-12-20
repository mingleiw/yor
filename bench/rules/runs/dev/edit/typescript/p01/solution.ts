export function transfer(balances: bigint[], src: bigint, dst: bigint, amount: bigint): bigint[] {
  const n = BigInt(balances.length);
  if (balances.some((b) => b < 0n)) throw new Error("negative balance");
  if (src < 0n || src >= n || dst < 0n || dst >= n || src === dst) throw new Error("bad account");
  if (amount < 1n || amount > balances[Number(src)]) throw new Error("bad amount");
  const out = balances.slice();
  out[Number(src)] -= amount;
  out[Number(dst)] += amount;
  return out;
}

// The es2020 lib has no console typings; node provides it at run time.
declare const console: { log(line: string): void };

// Account 0 is the house account: it collects a fee of 1 on every applied
// batch transfer that does not involve it.
export function apply_batch(balances: bigint[], ops: bigint[]): bigint[] {
  const b = balances.slice();
  const n = BigInt(b.length);
  for (let g = 0; g + 2 < ops.length; g += 3) {
    const s = ops[g], d = ops[g + 1], a = ops[g + 2];
    const accountsOk = s >= 0n && s < n && d >= 0n && d < n && s !== d;
    const fee = accountsOk && s !== 0n && d !== 0n ? 1n : 0n;
    if (accountsOk && a >= 1n && a + fee <= b[Number(s)]) {
      b[Number(s)] -= a + fee;
      b[Number(d)] += a;
      if (fee > 0n) b[0] += fee;
    } else {
      console.log(`REFUSED ${s} ${d} ${a}`);
    }
  }
  return b;
}

export function richest(balances: bigint[]): bigint {
  let best = 0;
  for (let i = 1; i < balances.length; i++) if (balances[i] > balances[best]) best = i;
  return BigInt(best);
}
