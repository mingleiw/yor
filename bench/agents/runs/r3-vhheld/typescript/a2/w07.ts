interface Order {
  id: bigint;
  side: bigint;
  price: bigint;
  qty: bigint;
  prio: number;
}

export function order_book(ops: bigint[]): bigint[] {
  const argc: Record<string, number> = { "1": 3, "2": 2, "3": 1, "4": 2, "5": 3 };
  const cmds: bigint[][] = [];
  let i = 0;
  while (i < ops.length) {
    const op = ops[i];
    const n = op >= 1n && op <= 5n ? argc[op.toString()] : undefined;
    if (n === undefined) return [-1n];
    if (i + n >= ops.length) return [-1n];
    cmds.push(ops.slice(i, i + n + 1));
    i += n + 1;
  }
  const book: Order[] = [];
  let nextId = 1n;
  let prioCounter = 0;
  let T = 0n,
    Q = 0n,
    V = 0n;
  const statuses: bigint[] = [];
  const validQty = (q: bigint): boolean => q >= 1n && q <= 1000000000n;
  const validPrice = (p: bigint): boolean => p >= 1n && p <= 1000000n;
  const bestOpp = (side: bigint): Order | undefined => {
    let best: Order | undefined;
    for (const o of book) {
      if (o.side === side) continue;
      if (best === undefined) best = o;
      else if (side === 0n) {
        // buyer: best sell = lowest price
        if (o.price < best.price || (o.price === best.price && o.prio < best.prio)) best = o;
      } else {
        if (o.price > best.price || (o.price === best.price && o.prio < best.prio)) best = o;
      }
    }
    return best;
  };
  const removeOrder = (o: Order): void => {
    const k = book.indexOf(o);
    if (k >= 0) book.splice(k, 1);
  };
  const execute = (side: bigint, price: bigint | null, qty: bigint, rest: boolean): void => {
    const id = nextId++;
    let left = qty;
    while (left > 0n) {
      const b = bestOpp(side);
      if (b === undefined) break;
      if (price !== null) {
        if (side === 0n && b.price > price) break;
        if (side === 1n && b.price < price) break;
      }
      const tq = left < b.qty ? left : b.qty;
      T += 1n;
      Q += tq;
      V += tq * b.price;
      left -= tq;
      b.qty -= tq;
      if (b.qty === 0n) removeOrder(b);
    }
    if (rest && left > 0n && price !== null) {
      book.push({ id, side, price, qty: left, prio: ++prioCounter });
    }
  };
  for (const c of cmds) {
    const op = c[0];
    let ok = false;
    if (op === 1n || op === 5n) {
      const [, side, price, qty] = c;
      if ((side === 0n || side === 1n) && validQty(qty) && validPrice(price)) {
        ok = true;
        execute(side, price, qty, op === 1n);
      }
    } else if (op === 2n) {
      const [, side, qty] = c;
      if ((side === 0n || side === 1n) && validQty(qty) && bestOpp(side) !== undefined) {
        ok = true;
        execute(side, null, qty, false);
      }
    } else if (op === 3n) {
      const o = book.find((x) => x.id === c[1]);
      if (o !== undefined) {
        ok = true;
        removeOrder(o);
      }
    } else if (op === 4n) {
      const o = book.find((x) => x.id === c[1]);
      const qty = c[2];
      if (o !== undefined && validQty(qty)) {
        ok = true;
        if (qty > o.qty) o.prio = ++prioCounter;
        o.qty = qty;
      }
    }
    statuses.push(ok ? 1n : 0n);
  }
  let B = 0n,
    A = 0n,
    BQ = 0n,
    AQ = 0n;
  let hasB = false,
    hasA = false;
  for (const o of book) {
    if (o.side === 0n) {
      BQ += o.qty;
      if (!hasB || o.price > B) B = o.price;
      hasB = true;
    } else {
      AQ += o.qty;
      if (!hasA || o.price < A) A = o.price;
      hasA = true;
    }
  }
  return [T, Q, V, B, A, BQ, AQ, ...statuses];
}
