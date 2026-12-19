function countUpTo(n: bigint): bigint {
  // number of palindromes x with 0 <= x <= n
  if (n < 0n) return 0n;
  if (n < 10n) return n + 1n;
  const s = n.toString();
  const L = s.length;
  let total = 10n; // length 1: 0..9
  for (let d = 2; d < L; d++) {
    total += 9n * 10n ** BigInt(Math.ceil(d / 2) - 1);
  }
  const k = Math.ceil(L / 2);
  const half = BigInt(s.slice(0, k));
  total += half - 10n ** BigInt(k - 1);
  const hs = half.toString();
  const mirror = hs.slice(0, L - k).split("").reverse().join("");
  const pal = BigInt(hs + mirror);
  if (pal <= n) total += 1n;
  return total;
}

export function palindrome_count(lo: bigint, hi: bigint): bigint {
  if (hi < lo) return 0n;
  return countUpTo(hi) - countUpTo(lo - 1n);
}
