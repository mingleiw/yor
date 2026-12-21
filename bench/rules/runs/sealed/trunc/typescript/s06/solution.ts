const MAX_LEVEL = 1_000_000_000_000n; // the most an item can hold (10^12)

/** Returns the stock left after the order; throws on any invalid order. Inputs are not modified. */
export function reserve_stock(stock: bigint[], order: bigint[]): bigint[] {
  if (stock.length !== order.length) {
    throw new Error(`reserve_stock: order has ${order.length} lines but stock has ${stock.length}`);
  }
  const result: bigint[] = new Array(stock.length);
  for (let i = 0; i < stock.length; i++) {
    const have = stock[i];
    const want = order[i];
    if (have < 0n) throw new Error(`reserve_stock: negative stock at item ${i}`);
    if (want < 0n) throw new Error(`reserve_stock: negative order at item ${i}`);
    if (want > have) throw new Error(`reserve_stock: item ${i} orders ${want} but only ${have} in stock`);
    result[i] = have - want;
  }
  return result;
}

/** Returns, per item, the fewest packs needed to reach its min level (0 if already there). */
export function restock_plan(stock: bigint[], min_level: bigint[], pack: bigint): bigint[] {
  if (stock.length !== min_level.length) {
    throw new Error(`restock_plan: min_level has ${min_level.length} entries but stock has ${stock.length}`);
  }
  if (pack < 1n) throw new Error(`restock_plan: pack must be >= 1, got ${pack}`);
  const result: bigint[] = new Array(stock.length);
  for (let i = 0; i < stock.length; i++) {
    const shortfall = min_level[i] - stock[i];
    // ceil(shortfall / pack) for a positive shortfall; bigint division truncates toward zero.
    result[i] = shortfall > 0n ? (shortfall + pack - 1n) / pack : 0n;
  }
  return result;
}

/** Returns the final levels after applying each valid (item, delta) pair in order. Inputs are not modified. */
export function replay_moves(stock: bigint[], moves: bigint[]): bigint[] {
  const levels = stock.slice();
  const count = BigInt(levels.length);
  for (let k = 0; k + 1 < moves.length; k += 2) {
    const item = moves[k];
    const delta = moves[k + 1];
    if (item < 0n || item >= count) continue;
    const idx = Number(item);
    const next = levels[idx] + delta;
    if (next < 0n || next > MAX_LEVEL) continue;
    levels[idx] = next;
  }
  return levels;
}
