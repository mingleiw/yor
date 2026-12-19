function floorDiv(n: bigint, d: bigint): bigint {
  const q = n / d;
  const r = n % d;
  return r !== 0n && (r < 0n) !== (d < 0n) ? q - 1n : q;
}

export function mean_floor(a: bigint[]): bigint {
  if (a.length === 0) return 0n;
  let sum = 0n;
  for (const x of a) sum += x;
  return floorDiv(sum, BigInt(a.length));
}
