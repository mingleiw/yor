const CAPACITY = 1000000000n;
const MAX_RESTOCK = 1000000n;

function isLevel(v: bigint): boolean {
  return v >= 0n && v <= CAPACITY;
}

function inRange(stock: bigint[], item: bigint): boolean {
  return item >= 0n && item < BigInt(stock.length);
}

function canReserve(stock: bigint[], item: bigint, qty: bigint): boolean {
  return inRange(stock, item) && qty >= 1n && qty <= stock[Number(item)];
}

function canRestock(stock: bigint[], item: bigint, qty: bigint): boolean {
  return (
    inRange(stock, item) &&
    qty >= 1n &&
    qty <= MAX_RESTOCK &&
    stock[Number(item)] + qty <= CAPACITY
  );
}

export function reserve(stock: bigint[], item: bigint, qty: bigint): bigint[] {
  if (!inRange(stock, item)) throw new RangeError("reserve: item out of range");
  if (qty < 1n) throw new RangeError("reserve: qty must be at least 1");
  if (qty > stock[Number(item)]) throw new RangeError("reserve: qty exceeds stock level");
  const out = stock.slice();
  out[Number(item)] -= qty;
  return out;
}

export function restock(stock: bigint[], item: bigint, qty: bigint): bigint[] {
  if (!inRange(stock, item)) throw new RangeError("restock: item out of range");
  if (qty < 1n || qty > MAX_RESTOCK) throw new RangeError("restock: qty outside 1..1000000");
  if (stock[Number(item)] + qty > CAPACITY) throw new RangeError("restock: result above shelf capacity");
  const out = stock.slice();
  out[Number(item)] += qty;
  return out;
}

export function total_units(stock: bigint[]): bigint {
  let sum = 0n;
  for (const v of stock) {
    if (!isLevel(v)) throw new RangeError("total_units: stock level out of range");
    sum += v;
  }
  return sum;
}

export function apply_orders(stock: bigint[], orders: bigint[]): bigint[] {
  // Work on one private copy so the whole batch is O(len(stock) + len(orders)).
  const out = stock.slice();
  const groups = Math.floor(orders.length / 3);
  for (let g = 0; g < groups; g++) {
    const op = orders[3 * g];
    const item = orders[3 * g + 1];
    const qty = orders[3 * g + 2];
    if (op === 0n && canReserve(out, item, qty)) {
      out[Number(item)] -= qty;
    } else if (op === 1n && canRestock(out, item, qty)) {
      out[Number(item)] += qty;
    }
  }
  return out;
}

export function low_items(stock: bigint[], threshold: bigint): bigint[] {
  if (!isLevel(threshold)) throw new RangeError("low_items: threshold outside 0..1000000000");
  const out: bigint[] = [];
  for (let i = 0; i < stock.length; i++) {
    if (!isLevel(stock[i])) throw new RangeError("low_items: stock level out of range");
    if (stock[i] < threshold) out.push(BigInt(i));
  }
  return out;
}

export function check_pin(pin: bigint[], given: bigint[]): boolean {
  if (pin.length === 0) throw new RangeError("check_pin: pin must be non-empty");
  // Validate without branching on any digit: fold out-of-range flags, decide once.
  let bad = 0;
  for (let i = 0; i < pin.length; i++) bad |= Number(pin[i] < 0n) | Number(pin[i] > 9n);
  for (let i = 0; i < given.length; i++) bad |= Number(given[i] < 0n) | Number(given[i] > 9n);
  if (bad !== 0) throw new RangeError("check_pin: digit outside 0..9");
  // Compare every position of pin, never stopping early; a missing position counts as a mismatch.
  let diff = Number(pin.length !== given.length);
  for (let i = 0; i < pin.length; i++) {
    const g = i < given.length ? given[i] : 10n;
    diff |= Number(pin[i] ^ g);
  }
  return diff === 0;
}
