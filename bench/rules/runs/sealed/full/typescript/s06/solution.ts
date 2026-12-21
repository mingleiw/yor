// Stock levels module. Pure functions: no output, no I/O, no shared state.

const MAX_LEVEL = 1_000_000_000_000n; // the most an item can hold (10^12)

/** Returns new stock levels after taking `order` out of `stock`; throws on an invalid order. */
export function reserve_stock(stock: bigint[], order: bigint[]): bigint[] {
  if (stock.length !== order.length) {
    throw new Error(`reserve_stock: order has ${order.length} lines but stock has ${stock.length}`);
  }
  const result: bigint[] = new Array(stock.length);
  for (let i = 0; i < stock.length; i++) {
    const have = stock[i];
    const want = order[i];
    if (have < 0n) throw new Error(`reserve_stock: stock[${i}] is negative (${have})`);
    if (want < 0n) throw new Error(`reserve_stock: order[${i}] is negative (${want})`);
    if (want > have) throw new Error(`reserve_stock: order[${i}] = ${want} exceeds stock ${have}`);
    result[i] = have - want;
  }
  return result;
}

/** Returns, per item, the fewest packs of `pack` units that bring it up to its min level. */
export function restock_plan(stock: bigint[], min_level: bigint[], pack: bigint): bigint[] {
  if (stock.length !== min_level.length) {
    throw new Error(`restock_plan: min_level has ${min_level.length} entries but stock has ${stock.length}`);
  }
  if (pack < 1n) throw new Error(`restock_plan: pack must be >= 1, got ${pack}`);
  const result: bigint[] = new Array(stock.length);
  for (let i = 0; i < stock.length; i++) {
    const shortfall = min_level[i] - stock[i];
    // ceil(shortfall / pack) for a positive shortfall; bigint division truncates.
    result[i] = shortfall > 0n ? (shortfall + pack - 1n) / pack : 0n;
  }
  return result;
}

/** Returns final stock levels after applying the valid (item, delta) pairs of `moves` in order. */
export function replay_moves(stock: bigint[], moves: bigint[]): bigint[] {
  const levels = stock.slice();
  const n = BigInt(levels.length);
  const pairEnd = moves.length - (moves.length % 2); // a trailing unpaired number is ignored
  for (let k = 0; k < pairEnd; k += 2) {
    const item = moves[k];
    const delta = moves[k + 1];
    if (typeof item !== "bigint" || typeof delta !== "bigint") continue;
    if (item < 0n || item >= n) continue;
    const idx = Number(item);
    const next = levels[idx] + delta;
    if (next < 0n || next > MAX_LEVEL) continue;
    levels[idx] = next;
  }
  return levels;
}
