export function bowling(rolls: bigint[]): bigint {
  const n = rolls.length;
  const r: number[] = rolls.map((x) => Number(x));
  for (const x of r) if (!(x >= 0 && x <= 10)) return -1n;
  let idx = 0;
  let score = 0;
  for (let f = 0; f < 9; f++) {
    if (idx >= n) return -1n;
    if (r[idx] === 10) {
      if (idx + 2 >= n) return -1n;
      score += 10 + r[idx + 1] + r[idx + 2];
      idx += 1;
    } else {
      if (idx + 1 >= n) return -1n;
      const s = r[idx] + r[idx + 1];
      if (s > 10) return -1n;
      if (s === 10) {
        if (idx + 2 >= n) return -1n;
        score += 10 + r[idx + 2];
      } else {
        score += s;
      }
      idx += 2;
    }
  }
  // frame 10
  if (idx + 1 >= n) return -1n;
  const a = r[idx];
  const b = r[idx + 1];
  if (a === 10) {
    if (idx + 2 >= n) return -1n;
    const c = r[idx + 2];
    if (b !== 10 && b + c > 10) return -1n;
    score += a + b + c;
    idx += 3;
  } else if (a + b === 10) {
    if (idx + 2 >= n) return -1n;
    score += a + b + r[idx + 2];
    idx += 3;
  } else if (a + b < 10) {
    score += a + b;
    idx += 2;
  } else {
    return -1n;
  }
  if (idx !== n) return -1n;
  return BigInt(score);
}
