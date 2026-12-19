function evalHand(cards: number[]): number[] {
  const ranks = cards.map((c) => c % 13);
  const suits = cards.map((c) => Math.floor(c / 13));
  const cnt = new Array<number>(13).fill(0);
  for (const r of ranks) cnt[r]++;
  // groups sorted by count desc, then rank desc
  const groups: Array<[number, number]> = [];
  for (let r = 12; r >= 0; r--) if (cnt[r] > 0) groups.push([cnt[r], r]);
  groups.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
  const desc = ranks.slice().sort((a, b) => b - a);
  const flush = suits.every((s) => s === suits[0]);
  let straightHigh = -1;
  if (groups.length === 5) {
    if (desc[0] - desc[4] === 4) straightHigh = desc[0];
    else if (desc[0] === 12 && desc[1] === 3 && desc[4] === 0) straightHigh = 3;
  }
  if (groups[0][0] === 5) return [9, groups[0][1]];
  if (straightHigh >= 0 && flush) return [8, straightHigh];
  if (groups[0][0] === 4) return [7, groups[0][1], groups[1][1]];
  if (groups[0][0] === 3 && groups[1][0] === 2) return [6, groups[0][1], groups[1][1]];
  if (flush) return [5, ...desc];
  if (straightHigh >= 0) return [4, straightHigh];
  if (groups[0][0] === 3) return [3, groups[0][1], groups[1][1], groups[2][1]];
  if (groups[0][0] === 2 && groups[1][0] === 2) return [2, groups[0][1], groups[1][1], groups[2][1]];
  if (groups[0][0] === 2) return [1, groups[0][1], groups[1][1], groups[2][1], groups[3][1]];
  return [0, ...desc];
}

function cmpKey(a: number[], b: number[]): number {
  const L = Math.max(a.length, b.length);
  for (let i = 0; i < L; i++) {
    const x = i < a.length ? a[i] : -1;
    const y = i < b.length ? b[i] : -1;
    if (x !== y) return x < y ? -1 : 1;
  }
  return 0;
}

function bestKey(hand: number[]): number[] {
  const fixed = hand.filter((c) => c < 52);
  const jokers = hand.length - fixed.length;
  if (jokers === 0) return evalHand(fixed);
  let best: number[] | null = null;
  if (jokers === 1) {
    for (let a = 0; a < 52; a++) {
      const k = evalHand([...fixed, a]);
      if (best === null || cmpKey(k, best) > 0) best = k;
    }
  } else {
    for (let a = 0; a < 52; a++) {
      for (let b = a; b < 52; b++) {
        const k = evalHand([...fixed, a, b]);
        if (best === null || cmpKey(k, best) > 0) best = k;
      }
    }
  }
  return best as number[];
}

export function poker_compare(a: bigint[], b: bigint[]): bigint {
  if (a.length !== 5 || b.length !== 5) return 2n;
  const all = [...a, ...b];
  const seen = new Set<bigint>();
  for (const c of all) {
    if (c < 0n || c > 53n) return 2n;
    if (seen.has(c)) return 2n;
    seen.add(c);
  }
  const ka = bestKey(a.map((x) => Number(x)));
  const kb = bestKey(b.map((x) => Number(x)));
  const r = cmpKey(ka, kb);
  return r > 0 ? 1n : r < 0 ? -1n : 0n;
}
