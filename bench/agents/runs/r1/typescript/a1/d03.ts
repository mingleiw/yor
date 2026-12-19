function floorDiv(n: bigint, d: bigint): bigint {
  const q = n / d;
  const r = n % d;
  return r !== 0n && (r < 0n) !== (d < 0n) ? q - 1n : q;
}

export function midpoint(lo: bigint, hi: bigint): bigint {
  return floorDiv(lo + hi, 2n);
}
