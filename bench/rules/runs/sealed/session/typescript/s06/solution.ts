// Stock levels module. See SPEC.md, TICKETS.md and RULES.md.

const MAX_LEVEL = 1_000_000_000n; // Ticket 3: bins hold at most 10^9 units.
const MAX_PACKS = 50n; // Ticket 1: suppliers take at most 50 packs per item.

export function reserve_stock(stock: bigint[], order: bigint[]): bigint[] {
  if (stock.length !== order.length) {
    throw new Error("reserve_stock: stock and order have different lengths");
  }
  const result: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    const have = stock[i];
    const take = order[i];
    if (have < 0n || take < 0n) {
      throw new Error(`reserve_stock: negative number at item ${i}`);
    }
    if (take > have) {
      // RULES.md: a line asking for more than is in stock is refused loudly.
      throw new Error(`reserve_stock: item ${i} asks for ${take} but only ${have} on hand`);
    }
    result.push(have - take);
  }
  return result;
}

export function restock_plan(stock: bigint[], min_level: bigint[], pack: bigint): bigint[] {
  if (stock.length !== min_level.length) {
    throw new Error("restock_plan: stock and min_level have different lengths");
  }
  if (pack <= 0n) {
    throw new Error("restock_plan: pack must be at least 1");
  }
  const result: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    const shortfall = min_level[i] - stock[i];
    if (shortfall <= 0n) {
      result.push(0n);
      continue;
    }
    const packs = (shortfall + pack - 1n) / pack; // ceiling division
    result.push(packs > MAX_PACKS ? MAX_PACKS : packs);
  }
  return result;
}

export function replay_moves(stock: bigint[], moves: bigint[]): bigint[] {
  const levels = stock.slice();
  const n = BigInt(levels.length);
  for (let k = 0; k + 1 < moves.length; k += 2) {
    const item = moves[k];
    const delta = moves[k + 1];
    if (typeof item !== "bigint" || typeof delta !== "bigint") continue;
    if (item < 0n || item >= n) continue;
    const idx = Number(item);
    let next = levels[idx] + delta;
    if (next < 0n) next = 0n; // Ticket 2: shrinkage clamps to 0.
    if (next > MAX_LEVEL) continue; // above the bin limit: skip the pair.
    levels[idx] = next;
  }
  return levels;
}
