function evalHand(cards: number[]): number[] {
  const ranks = cards.map((c) => c % 13);
  const suits = cards.map((c) => Math.floor(c / 13));
  const cnt = new Array(13).fill(0);
  for (const r of ranks) cnt[r]++;
  // groups sorted by count desc then rank desc
  const groups: [number, number][] = [];
  for (let r = 12; r >= 0; r--) if (cnt[r] > 0) groups.push([cnt[r], r]);
  groups.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
  const flush = suits.every((s) => s === suits[0]);
  let straightHigh = -1;
  if (groups.length === 5) {
    const sorted = [...ranks].sort((a, b) => b - a);
    if (sorted[0] - sorted[4] === 4) straightHigh = sorted[0];
    else if (sorted[0] === 12 && sorted[1] === 3 && sorted[4] === 0) straightHigh = 3;
  }
  const desc = [...ranks].sort((a, b) => b - a);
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

function cmp(a: number[], b: number[]): number {
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    const x = a[i] ?? -1;
    const y = b[i] ?? -1;
    if (x !== y) return x > y ? 1 : -1;
  }
  return 0;
}

function best(hand: number[]): number[] {
  const fixed = hand.filter((c) => c < 52);
  const jokers = hand.length - fixed.length;
  if (jokers === 0) return evalHand(fixed);
  let bestKey: number[] | null = null;
  if (jokers === 1) {
    for (let a = 0; a < 52; a++) {
      const k = evalHand([...fixed, a]);
      if (bestKey === null || cmp(k, bestKey) > 0) bestKey = k;
    }
  } else {
    for (let a = 0; a < 52; a++)
      for (let b = a; b < 52; b++) {
        const k = evalHand([...fixed, a, b]);
        if (bestKey === null || cmp(k, bestKey) > 0) bestKey = k;
      }
  }
  return bestKey as number[];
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
  const ka = best(a.map(Number));
  const kb = best(b.map(Number));
  return BigInt(cmp(ka, kb));
}
