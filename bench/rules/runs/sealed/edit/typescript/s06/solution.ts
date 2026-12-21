const LIMIT = 1000000000000n;

export function reserve_stock(stock: bigint[], order: bigint[]): bigint[] {
  if (order.length !== stock.length) throw new Error("the order and the stock list have different lengths");
  for (let i = 0; i < stock.length; i++) {
    if (stock[i] < 0n || order[i] < 0n) throw new Error(`negative quantity for item ${i}`);
    if (order[i] > stock[i]) throw new Error(`item ${i}: the order asks for more than is in stock`);
  }
  return stock.map((s, i) => s - order[i]);
}

export function restock_plan(stock: bigint[], min_level: bigint[], pack: bigint): bigint[] {
  const out: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    const s = stock[i], m = min_level[i];
    // Below min_level: order the fewest packs that bring the item to at least 2 * min_level.
    out.push(s >= m ? 0n : (2n * m - s + pack - 1n) / pack);
  }
  return out;
}

export function replay_moves(stock: bigint[], moves: bigint[]): bigint[] {
  const b = stock.slice();
  const n = BigInt(b.length);
  for (let g = 0; g + 1 < moves.length; g += 2) {
    const item = moves[g], delta = moves[g + 1];
    if (item >= 0n && item < n) {
      const v = b[Number(item)] + delta;
      if (v >= 0n && v <= LIMIT) b[Number(item)] = v;
    }
  }
  return b;
}
