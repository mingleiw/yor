
const MAX_LEVEL = 1000000000000n; // 10^12

export function reserve_stock(stock: bigint[], order: bigint[]): bigint[] {
  if (order.length !== stock.length) {
    throw new Error("reserve_stock: order must be as long as stock");
  }
  const out: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    const s = stock[i];
    const o = order[i];
    if (s < 0n || o < 0n) {
      throw new Error("reserve_stock: negative number at index " + i);
    }
    if (o > s) {
      throw new Error("reserve_stock: order exceeds stock at index " + i);
    }
    out.push(s - o);
  }
  return out;
}

export function restock_plan(stock: bigint[], min_level: bigint[], pack: bigint): bigint[] {
  if (min_level.length !== stock.length) {
    throw new Error("restock_plan: min_level must be as long as stock");
  }
  if (pack < 1n || pack > MAX_LEVEL) {
    throw new Error("restock_plan: pack out of range 1..10^12");
  }
  const out: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    const s = stock[i];
    const m = min_level[i];
    if (s < 0n || s > MAX_LEVEL || m < 0n || m > MAX_LEVEL) {
      throw new Error("restock_plan: value out of range 0..10^12 at index " + i);
    }
    if (s >= m) {
      out.push(0n);
    } else {
      const need = m - s; // > 0
      out.push((need + pack - 1n) / pack); // ceiling division, all positive
    }
  }
  return out;
}

export function replay_moves(stock: bigint[], moves: bigint[]): bigint[] {
  const out: bigint[] = stock.slice();
  const n = BigInt(out.length);
  for (let k = 0; k + 1 < moves.length; k += 2) {
    const item = moves[k];
    const delta = moves[k + 1];
    if (item < 0n || item >= n) continue;
    const idx = Number(item);
    const next = out[idx] + delta;
    if (next < 0n || next > MAX_LEVEL) continue;
    out[idx] = next;
  }
  return out;
}
