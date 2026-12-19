export function rotate_right(a: bigint[], k: bigint): bigint[] {
  const n = a.length;
  if (n === 0) return [];
  const nb = BigInt(n);
  const s = Number(((k % nb) + nb) % nb);
  const out: bigint[] = new Array<bigint>(n);
  for (let i = 0; i < n; i++) out[(i + s) % n] = a[i];
  return out;
}
