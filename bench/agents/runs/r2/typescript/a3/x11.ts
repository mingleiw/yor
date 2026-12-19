export function bowling(rolls: bigint[]): bigint {
  for (const r of rolls) if (r < 0n || r > 10n) return -1n;
  const n = rolls.length;
  let i = 0;
  let score = 0n;
  for (let f = 0; f < 9; f++) {
    if (i >= n) return -1n;
    if (rolls[i] === 10n) {
      if (i + 2 >= n) return -1n; // need at least two more rolls (game must be complete anyway)
      score += 10n + rolls[i + 1] + rolls[i + 2];
      i += 1;
    } else {
      if (i + 1 >= n) return -1n;
      const s = rolls[i] + rolls[i + 1];
      if (s > 10n) return -1n;
      if (s === 10n) {
        if (i + 2 >= n) return -1n;
        score += 10n + rolls[i + 2];
      } else {
        score += s;
      }
      i += 2;
    }
  }
  // frame 10
  const rem = n - i;
  if (rem < 2) return -1n;
  const a = rolls[i], b = rolls[i + 1];
  if (a === 10n) {
    if (rem !== 3) return -1n;
    const c = rolls[i + 2];
    if (b !== 10n && b + c > 10n) return -1n;
    score += a + b + c;
  } else if (a + b === 10n) {
    if (rem !== 3) return -1n;
    score += a + b + rolls[i + 2];
  } else {
    if (a + b > 10n) return -1n;
    if (rem !== 2) return -1n;
    score += a + b;
  }
  return score;
}
