export function tennis_set(points: bigint[]): bigint[] {
  let gA = 0, gB = 0;
  let pA = 0, pB = 0;
  for (const p of points) {
    if (p === 1n) pA++;
    else pB++;
    const tiebreak = gA === 6 && gB === 6;
    const need = tiebreak ? 7 : 4;
    if (pA >= need && pA - pB >= 2) {
      gA++;
      pA = 0;
      pB = 0;
    } else if (pB >= need && pB - pA >= 2) {
      gB++;
      pA = 0;
      pB = 0;
    } else {
      continue;
    }
    if (tiebreak) {
      return [BigInt(gA), BigInt(gB), gA > gB ? 1n : 2n];
    }
    if (gA >= 6 && gA - gB >= 2) return [BigInt(gA), BigInt(gB), 1n];
    if (gB >= 6 && gB - gA >= 2) return [BigInt(gA), BigInt(gB), 2n];
  }
  return [BigInt(gA), BigInt(gB), 0n];
}
