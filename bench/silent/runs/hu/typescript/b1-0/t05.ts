export function capped_stock_value(prices: bigint[], cap: bigint, ops: bigint[]): bigint {
  const K = prices.length;
  const stock: bigint[] = new Array<bigint>(K).fill(0n);
  const nOps = Math.floor(ops.length / 3);
  for (let k = 0; k < nOps; k++) {
    const code = ops[3 * k];
    const x = Number(ops[3 * k + 1]);
    const y = ops[3 * k + 2];
    if (code === 1n) {
      const s = stock[x] + y;
      stock[x] = s > cap ? cap : s;
    } else if (code === 2n) {
      if (stock[x] >= y) stock[x] = stock[x] - y;
    } else if (code === 3n) {
      const yi = Number(y);
      const room = cap - stock[yi];
      const amt = stock[x] < room ? stock[x] : room;
      if (amt > 0n) {
        stock[x] = stock[x] - amt;
        stock[yi] = stock[yi] + amt;
      }
    }
  }
  let total = 0n;
  for (let i = 0; i < K; i++) total += stock[i] * prices[i];
  return total;
}
