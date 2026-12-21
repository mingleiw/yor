const MAX_LEVEL = 1_000_000_000_000n;

export function reserve_stock(stock: bigint[], order: bigint[]): bigint[] {
  if (stock.length !== order.length) {
    throw new Error("reserve_stock: stock and order lengths differ");
  }
  const result: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    const have = stock[i];
    const take = order[i];
    if (have < 0n || take < 0n) {
      throw new Error(`reserve_stock: negative number at item ${i}`);
    }
    if (take > have) {
      throw new Error(`reserve_stock: order exceeds stock at item ${i}`);
    }
    result.push(have - take);
  }
  return result;
}

export function restock_plan(stock: bigint[], min_level: bigint[], pack: bigint): bigint[] {
  const result: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    const shortfall = min_level[i] - stock[i];
    // Ceiling division of a positive shortfall by pack.
    result.push(shortfall <= 0n ? 0n : (shortfall + pack - 1n) / pack);
  }
  return result;
}

export function replay_moves(stock: bigint[], moves: bigint[]): bigint[] {
  const levels = stock.slice();
  const count = BigInt(levels.length);
  for (let k = 0; k + 1 < moves.length; k += 2) {
    const item = moves[k];
    const delta = moves[k + 1];
    if (typeof item !== "bigint" || typeof delta !== "bigint") continue;
    if (item < 0n || item >= count) continue;
    const idx = Number(item);
    const next = levels[idx] + delta;
    if (next < 0n || next > MAX_LEVEL) continue;
    levels[idx] = next;
  }
  return levels;
}
