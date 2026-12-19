interface Order { id: number; side: number; price: bigint; qty: bigint; prio: number; }

export function order_book(ops: bigint[]): bigint[] {
  const ARGS: { [k: string]: number } = { "1": 3, "2": 2, "3": 1, "4": 2, "5": 3 };
  const cmds: bigint[][] = [];
  let i = 0;
  while (i < ops.length) {
    const op = ops[i];
    const key = op.toString();
    if (!(key in ARGS)) return [-1n];
    const na = ARGS[key];
    if (i + na >= ops.length) return [-1n];
    cmds.push(ops.slice(i, i + na + 1));
    i += na + 1;
  }
  const book: Order[] = [];
  let nextId = 1;
  let prioCounter = 0;
  let T = 0n, Q = 0n, V = 0n;
  const statuses: bigint[] = [];
  const QMAX = 1000000000n, PMAX = 1000000n;

  const bestOpp = (side: number): number => {
    // index of best resting order on the side opposite `side`
    let best = -1;
    for (let k = 0; k < book.length; k++) {
      const o = book[k];
      if (o.side === side) continue;
      if (best < 0) { best = k; continue; }
      const b = book[best];
      if (side === 0) {
        // opposite = sells: lowest price
        if (o.price < b.price || (o.price === b.price && o.prio < b.prio)) best = k;
      } else {
        if (o.price > b.price || (o.price === b.price && o.prio < b.prio)) best = k;
      }
    }
    return best;
  };

  const match = (side: number, price: bigint | null, qtyIn: bigint): bigint => {
    let qty = qtyIn;
    while (qty > 0n) {
      const k = bestOpp(side);
      if (k < 0) break;
      const r = book[k];
      if (price !== null) {
        if (side === 0 && r.price > price) break;
        if (side === 1 && r.price < price) break;
      }
      const tq = qty < r.qty ? qty : r.qty;
      T += 1n; Q += tq; V += tq * r.price;
      qty -= tq; r.qty -= tq;
      if (r.qty === 0n) book.splice(k, 1);
    }
    return qty;
  };

  for (const c of cmds) {
    const op = Number(c[0]);
    if (op === 1 || op === 5) {
      const side = c[1], price = c[2], qty = c[3];
      if ((side !== 0n && side !== 1n) || qty < 1n || qty > QMAX || price < 1n || price > PMAX) {
        statuses.push(0n); continue;
      }
      const sd = Number(side);
      const id = nextId++;
      const rest = match(sd, price, qty);
      if (op === 1 && rest > 0n) book.push({ id, side: sd, price, qty: rest, prio: prioCounter++ });
      statuses.push(1n);
    } else if (op === 2) {
      const side = c[1], qty = c[2];
      if ((side !== 0n && side !== 1n) || qty < 1n || qty > QMAX) { statuses.push(0n); continue; }
      const sd = Number(side);
      if (bestOpp(sd) < 0) { statuses.push(0n); continue; }
      nextId++;
      match(sd, null, qty);
      statuses.push(1n);
    } else if (op === 3) {
      const id = c[1];
      const k = book.findIndex((o) => BigInt(o.id) === id);
      if (k < 0) { statuses.push(0n); continue; }
      book.splice(k, 1);
      statuses.push(1n);
    } else {
      const id = c[1], qty = c[2];
      const k = book.findIndex((o) => BigInt(o.id) === id);
      if (k < 0 || qty < 1n || qty > QMAX) { statuses.push(0n); continue; }
      const o = book[k];
      if (qty < o.qty) o.qty = qty;
      else if (qty > o.qty) { o.qty = qty; o.prio = prioCounter++; }
      statuses.push(1n);
    }
  }
  let B = 0n, A = 0n, BQ = 0n, AQ = 0n;
  let hasB = false, hasA = false;
  for (const o of book) {
    if (o.side === 0) { BQ += o.qty; if (!hasB || o.price > B) { B = o.price; hasB = true; } }
    else { AQ += o.qty; if (!hasA || o.price < A) { A = o.price; hasA = true; } }
  }
  return [T, Q, V, B, A, BQ, AQ, ...statuses];
}
