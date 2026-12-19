const MAXLEN = 20;
const MAXS = 200;
// ways[len][t]: number of digit strings of length len (leading zeros allowed) with digit sum t
const ways: bigint[][] = (() => {
  const w: bigint[][] = [];
  for (let l = 0; l <= MAXLEN; l++) {
    const row: bigint[] = new Array(MAXS + 1).fill(0n);
    if (l === 0) row[0] = 1n;
    else {
      const prev = w[l - 1];
      for (let t = 0; t <= MAXS; t++) {
        let acc = 0n;
        for (let d = 0; d <= 9 && d <= t; d++) acc += prev[t - d];
        row[t] = acc;
      }
    }
    w.push(row);
  }
  return w;
})();

// count of x in [0, m] with digit sum s; m < 0 gives 0
function countUpTo(m: bigint, s: number): bigint {
  if (m < 0n) return 0n;
  const ds = m.toString().split("").map((c) => c.charCodeAt(0) - 48);
  const L = ds.length;
  let total = 0n;
  let prefix = 0;
  for (let i = 0; i < L; i++) {
    const rem = L - i - 1;
    for (let d = 0; d < ds[i]; d++) {
      const t = s - prefix - d;
      if (t >= 0 && t <= MAXS) total += ways[rem][t];
    }
    prefix += ds[i];
    if (prefix > s) return total;
  }
  if (prefix === s) total += 1n;
  return total;
}

function countRange(a: bigint, b: bigint, s: number): bigint {
  // 0 <= a, a <= b expected; returns 0 if empty
  if (a > b) return 0n;
  return countUpTo(b, s) - countUpTo(a - 1n, s);
}

export function digit_sum_count(lo: bigint, hi: bigint, s: bigint): bigint {
  if (lo > hi) return 0n;
  if (s < 0n || s > BigInt(MAXS)) return 0n;
  const S = Number(s);
  let total = 0n;
  // non-negative part
  const pa = lo > 0n ? lo : 0n;
  if (hi >= 0n) total += countRange(pa, hi, S);
  // negative part: x in [lo, min(hi,-1)] -> |x| in [max(1,-hi), -lo]
  if (lo < 0n) {
    const negHi = hi < -1n ? hi : -1n;
    total += countRange(-negHi, -lo, S);
  }
  return total;
}
