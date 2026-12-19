function countUpTo(x: bigint): bigint {
  // number of palindromes in [0, x]
  if (x < 0n) return 0n;
  if (x < 10n) return x + 1n;
  const s = x.toString();
  const D = s.length;
  let total = 10n; // all 1-digit (0..9)
  for (let d = 2; d < D; d++) {
    total += 9n * 10n ** BigInt(Math.ceil(d / 2) - 1);
  }
  const half = Math.ceil(D / 2);
  const hs = s.slice(0, half);
  const h = BigInt(hs);
  total += h - 10n ** BigInt(half - 1);
  const rev = hs.slice(0, D - half).split("").reverse().join("");
  const pal = BigInt(hs + rev);
  if (pal <= x) total += 1n;
  return total;
}

export function palindrome_count(lo: bigint, hi: bigint): bigint {
  if (hi < lo) return 0n;
  return countUpTo(hi) - countUpTo(lo - 1n);
}
