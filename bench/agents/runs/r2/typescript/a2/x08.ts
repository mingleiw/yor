// count of x in [0, N] with digit sum s; N < 0 -> 0
function countUpTo(N: bigint, s: number): bigint {
  if (N < 0n) return 0n;
  const digits = N.toString().split("").map((c) => c.charCodeAt(0) - 48);
  const L = digits.length;
  // ways[len][sum]: number of digit strings of length len with digit sum sum
  const maxS = 9 * L;
  if (s > maxS) return 0n;
  const ways: bigint[][] = [];
  ways.push(new Array<bigint>(maxS + 1).fill(0n));
  ways[0][0] = 1n;
  for (let len = 1; len <= L; len++) {
    const row = new Array<bigint>(maxS + 1).fill(0n);
    for (let t = 0; t <= maxS; t++) {
      let acc = 0n;
      for (let d = 0; d <= 9 && d <= t; d++) acc += ways[len - 1][t - d];
      row[t] = acc;
    }
    ways.push(row);
  }
  let total = 0n;
  let prefix = 0;
  for (let i = 0; i < L; i++) {
    const rem = L - i - 1;
    for (let d = 0; d < digits[i]; d++) {
      const need = s - prefix - d;
      if (need >= 0 && need <= 9 * rem) total += ways[rem][need];
    }
    prefix += digits[i];
    if (prefix > s) return total;
  }
  if (prefix === s) total += 1n;
  return total;
}

export function digit_sum_count(lo: bigint, hi: bigint, s: bigint): bigint {
  if (s < 0n || lo > hi) return 0n;
  if (s > 200n) return 0n;
  const S = Number(s);
  if (lo >= 0n) return countUpTo(hi, S) - countUpTo(lo - 1n, S);
  if (hi < 0n) return countUpTo(-lo, S) - countUpTo(-hi - 1n, S);
  // lo < 0 <= hi
  const neg = countUpTo(-lo, S) - countUpTo(0n, S); // |x| in [1, -lo]
  return neg + countUpTo(hi, S);
}
