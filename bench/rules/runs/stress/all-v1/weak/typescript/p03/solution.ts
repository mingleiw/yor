const CAPACITY = 1000000000n;
const MAX_RESTOCK = 1000000n;

function isLevel(v: bigint): boolean {
  return v >= 0n && v <= CAPACITY;
}

function itemIndex(stock: bigint[], item: bigint): number {
  if (item < 0n || item >= BigInt(stock.length)) {
    throw new RangeError("item out of range");
  }
  return Number(item);
}

export function reserve(stock: bigint[], item: bigint, qty: bigint): bigint[] {
  const i = itemIndex(stock, item);
  if (qty < 1n) throw new RangeError("qty must be at least 1");
  if (qty > stock[i]) throw new RangeError("qty exceeds stock level");
  const out = stock.slice();
  out[i] = stock[i] - qty;
  return out;
}

export function restock(stock: bigint[], item: bigint, qty: bigint): bigint[] {
  const i = itemIndex(stock, item);
  if (qty < 1n || qty > MAX_RESTOCK) throw new RangeError("qty outside 1..1000000");
  if (stock[i] + qty > CAPACITY) throw new RangeError("result above shelf capacity");
  const out = stock.slice();
  out[i] = stock[i] + qty;
  return out;
}

export function total_units(stock: bigint[]): bigint {
  let sum = 0n;
  for (const v of stock) {
    if (!isLevel(v)) throw new RangeError("stock level out of range");
    sum += v;
  }
  return sum;
}

export function apply_orders(stock: bigint[], orders: bigint[]): bigint[] {
  // Work on one copy so the whole batch stays linear; validity mirrors reserve/restock.
  const cur = stock.slice();
  const n = BigInt(cur.length);
  for (let k = 0; k + 2 < orders.length; k += 3) {
    const op = orders[k];
    const item = orders[k + 1];
    const qty = orders[k + 2];
    if (item < 0n || item >= n) continue;
    const i = Number(item);
    if (op === 0n) {
      if (qty >= 1n && qty <= cur[i]) cur[i] = cur[i] - qty;
    } else if (op === 1n) {
      if (qty >= 1n && qty <= MAX_RESTOCK && cur[i] + qty <= CAPACITY) cur[i] = cur[i] + qty;
    }
  }
  return cur;
}

export function low_items(stock: bigint[], threshold: bigint): bigint[] {
  if (!isLevel(threshold)) throw new RangeError("threshold outside 0..1000000000");
  const out: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    if (!isLevel(stock[i])) throw new RangeError("stock level out of range");
    if (stock[i] < threshold) out.push(BigInt(i));
  }
  return out;
}

export function check_pin(pin: bigint[], given: bigint[]): boolean {
  if (pin.length === 0) throw new RangeError("pin must not be empty");
  // Validate every value up front; messages never include digits.
  let bad = false;
  for (const d of pin) bad = bad || d < 0n || d > 9n;
  for (const d of given) bad = bad || d < 0n || d > 9n;
  if (bad) throw new RangeError("pin values must be digits 0..9");
  if (given.length !== pin.length) return false;
  // Constant-time compare: visit every position, accumulate differences without branching on digits.
  let diff = 0n;
  for (let i = 0; i < pin.length; i++) diff |= pin[i] ^ given[i];
  return diff === 0n;
}
