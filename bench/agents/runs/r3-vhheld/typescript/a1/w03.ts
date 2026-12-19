function highScore(cards: number[]): number {
  const ranks = cards.map((c) => Math.floor(c / 4));
  const suits = cards.map((c) => c % 4);
  const flush = suits.every((s) => s === suits[0]);
  const cnt = new Array<number>(13).fill(0);
  for (const r of ranks) cnt[r]++;
  const distinct = cnt.filter((x) => x > 0).length;
  let straightHigh = -1;
  if (distinct === 5) {
    const mx = Math.max(...ranks);
    const mn = Math.min(...ranks);
    if (mx - mn === 4) straightHigh = mx;
    else if (cnt[12] && cnt[0] && cnt[1] && cnt[2] && cnt[3]) straightHigh = 3;
  }
  // groups sorted by count desc, then rank desc
  const groups: [number, number][] = [];
  for (let r = 12; r >= 0; r--) if (cnt[r] > 0) groups.push([cnt[r], r]);
  groups.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
  let cat: number;
  let tb: number[];
  if (straightHigh >= 0 && flush) {
    cat = 8;
    tb = [straightHigh];
  } else if (groups[0][0] === 4) {
    cat = 7;
    tb = groups.map((g) => g[1]);
  } else if (groups[0][0] === 3 && groups[1][0] === 2) {
    cat = 6;
    tb = groups.map((g) => g[1]);
  } else if (flush) {
    cat = 5;
    tb = groups.map((g) => g[1]);
  } else if (straightHigh >= 0) {
    cat = 4;
    tb = [straightHigh];
  } else if (groups[0][0] === 3) {
    cat = 3;
    tb = groups.map((g) => g[1]);
  } else if (groups[0][0] === 2 && groups[1][0] === 2) {
    cat = 2;
    tb = groups.map((g) => g[1]);
  } else if (groups[0][0] === 2) {
    cat = 1;
    tb = groups.map((g) => g[1]);
  } else {
    cat = 0;
    tb = groups.map((g) => g[1]);
  }
  let score = cat;
  for (let k = 0; k < 5; k++) score = score * 16 + (k < tb.length ? tb[k] + 1 : 0);
  return score;
}

// smaller is better; -1 if not qualifying
function lowScore(cards: number[]): number {
  const vals = cards.map((c) => {
    const r = Math.floor(c / 4);
    return r === 12 ? 1 : r + 2;
  });
  if (vals.some((v) => v > 8)) return -1;
  if (new Set(vals).size !== 5) return -1;
  vals.sort((a, b) => b - a);
  let s = 0;
  for (const v of vals) s = s * 16 + v;
  return s;
}

export function omaha_hilo(hole: bigint[], board: bigint[]): bigint[] {
  const L = hole.length;
  if (L < 8 || L > 24 || L % 4 !== 0 || board.length !== 5) return [-2n];
  const all = [...hole, ...board];
  const seen = new Set<number>();
  for (const cb of all) {
    if (cb < 0n || cb > 51n) return [-2n];
    const c = Number(cb);
    if (seen.has(c)) return [-2n];
    seen.add(c);
  }
  const h = hole.map(Number);
  const b = board.map(Number);
  const P = L / 4;
  const hi: number[] = [];
  const lo: number[] = [];
  for (let p = 0; p < P; p++) {
    const mine = h.slice(4 * p, 4 * p + 4);
    let bestHi = -1;
    let bestLo = -1;
    for (let i = 0; i < 4; i++)
      for (let j = i + 1; j < 4; j++)
        for (let x = 0; x < 5; x++)
          for (let y = x + 1; y < 5; y++)
            for (let z = y + 1; z < 5; z++) {
              const hand = [mine[i], mine[j], b[x], b[y], b[z]];
              const hs = highScore(hand);
              if (hs > bestHi) bestHi = hs;
              const ls = lowScore(hand);
              if (ls >= 0 && (bestLo < 0 || ls < bestLo)) bestLo = ls;
            }
    hi.push(bestHi);
    lo.push(bestLo);
  }
  const res: bigint[] = [];
  const maxHi = Math.max(...hi);
  for (let p = 0; p < P; p++) if (hi[p] === maxHi) res.push(BigInt(p));
  res.push(-1n);
  const qual = lo.filter((v) => v >= 0);
  if (qual.length > 0) {
    const minLo = Math.min(...qual);
    for (let p = 0; p < P; p++) if (lo[p] === minLo) res.push(BigInt(p));
  }
  return res;
}
