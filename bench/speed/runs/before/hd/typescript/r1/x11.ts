export function bowling(rolls: bigint[]): bigint {
  const r: number[] = [];
  for (const x of rolls) {
    if (x < 0n || x > 10n) return -1n;
    r.push(Number(x));
  }
  const n = r.length;
  let i = 0;
  let score = 0;
  for (let f = 0; f < 9; f++) {
    if (i >= n) return -1n;
    if (r[i] === 10) {
      if (i + 2 >= n) return -1n;
      score += 10 + r[i + 1] + r[i + 2];
      i += 1;
    } else {
      if (i + 1 >= n) return -1n;
      const s = r[i] + r[i + 1];
      if (s > 10) return -1n;
      if (s === 10) {
        if (i + 2 >= n) return -1n;
        score += 10 + r[i + 2];
      } else {
        score += s;
      }
      i += 2;
    }
  }
  // frame 10
  if (i + 1 >= n) return -1n;
  const a = r[i], b = r[i + 1];
  if (a === 10) {
    if (i + 2 >= n) return -1n;
    const c = r[i + 2];
    if (b !== 10 && b + c > 10) return -1n;
    score += a + b + c;
    i += 3;
  } else if (a + b === 10) {
    if (i + 2 >= n) return -1n;
    score += a + b + r[i + 2];
    i += 3;
  } else if (a + b < 10) {
    score += a + b;
    i += 2;
  } else {
    return -1n;
  }
  if (i !== n) return -1n;
  return BigInt(score);
}
