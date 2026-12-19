struct Resting {
    id: i64,
    side: i64,
    price: i64,
    qty: i64,
    prio: i64,
}

pub fn order_book(ops: &[i64]) -> Vec<i64> {
    // Split into commands first.
    let mut cmds: Vec<&[i64]> = Vec::new();
    let mut i = 0usize;
    while i < ops.len() {
        let argc = match ops[i] {
            1 => 3,
            2 => 2,
            3 => 1,
            4 => 2,
            5 => 3,
            _ => return vec![-1],
        };
        if i + 1 + argc > ops.len() {
            return vec![-1];
        }
        cmds.push(&ops[i..i + 1 + argc]);
        i += 1 + argc;
    }

    let mut book: Vec<Resting> = Vec::new();
    let mut next_id: i64 = 1;
    let mut next_prio: i64 = 0;
    let mut trades: i128 = 0;
    let mut qty_total: i128 = 0;
    let mut value: i128 = 0;
    let mut statuses: Vec<i64> = Vec::new();

    let valid_qty = |q: i64| (1..=1_000_000_000).contains(&q);
    let valid_price = |p: i64| (1..=1_000_000).contains(&p);

    for cmd in &cmds {
        let op = cmd[0];
        match op {
            1 | 2 | 5 => {
                let side = cmd[1];
                let (price, qty) = if op == 2 { (0, cmd[2]) } else { (cmd[2], cmd[3]) };
                if side != 0 && side != 1 {
                    statuses.push(0);
                    continue;
                }
                if !valid_qty(qty) {
                    statuses.push(0);
                    continue;
                }
                if op != 2 && !valid_price(price) {
                    statuses.push(0);
                    continue;
                }
                if op == 2 && !book.iter().any(|r| r.side != side) {
                    statuses.push(0);
                    continue;
                }
                statuses.push(1);
                let id = next_id;
                next_id += 1;
                let mut left = qty;
                while left > 0 {
                    // find best opposite resting order
                    let mut best: Option<usize> = None;
                    for (k, r) in book.iter().enumerate() {
                        if r.side == side {
                            continue;
                        }
                        best = match best {
                            None => Some(k),
                            Some(b) => {
                                let bo = &book[b];
                                let better = if side == 0 {
                                    r.price < bo.price || (r.price == bo.price && r.prio < bo.prio)
                                } else {
                                    r.price > bo.price || (r.price == bo.price && r.prio < bo.prio)
                                };
                                if better { Some(k) } else { Some(b) }
                            }
                        };
                    }
                    let b = match best {
                        None => break,
                        Some(b) => b,
                    };
                    let rp = book[b].price;
                    if op != 2 {
                        let ok = if side == 0 { rp <= price } else { rp >= price };
                        if !ok {
                            break;
                        }
                    }
                    let t = left.min(book[b].qty);
                    trades += 1;
                    qty_total += t as i128;
                    value += (t as i128) * (rp as i128);
                    left -= t;
                    book[b].qty -= t;
                    if book[b].qty == 0 {
                        book.remove(b);
                    }
                }
                if op == 1 && left > 0 {
                    book.push(Resting { id, side, price, qty: left, prio: next_prio });
                    next_prio += 1;
                }
            }
            3 => {
                let id = cmd[1];
                if let Some(k) = book.iter().position(|r| r.id == id) {
                    book.remove(k);
                    statuses.push(1);
                } else {
                    statuses.push(0);
                }
            }
            4 => {
                let id = cmd[1];
                let q = cmd[2];
                let pos = book.iter().position(|r| r.id == id);
                match pos {
                    Some(k) if valid_qty(q) => {
                        let r = &mut book[k];
                        if q > r.qty {
                            r.prio = next_prio;
                            next_prio += 1;
                        }
                        r.qty = q;
                        statuses.push(1);
                    }
                    _ => statuses.push(0),
                }
            }
            _ => unreachable!(),
        }
    }

    let bids = book.iter().filter(|r| r.side == 0);
    let asks = book.iter().filter(|r| r.side == 1);
    let b = bids.clone().map(|r| r.price).max().unwrap_or(0);
    let a = asks.clone().map(|r| r.price).min().unwrap_or(0);
    let bq: i64 = bids.map(|r| r.qty).sum();
    let aq: i64 = asks.map(|r| r.qty).sum();
    let mut out = vec![trades as i64, qty_total as i64, value as i64, b, a, bq, aq];
    out.extend(statuses);
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(order_book(&[]), vec![0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(order_book(&[6]), vec![-1]);
        assert_eq!(order_book(&[1, 0, 5]), vec![-1]);
        assert_eq!(order_book(&[3]), vec![-1]);
        // buy 10@100, sell 4@99 -> trade 4@100
        assert_eq!(
            order_book(&[1, 0, 100, 10, 1, 1, 99, 4]),
            vec![1, 4, 400, 100, 0, 6, 0, 1, 1]
        );
        // market with no opposite rejected
        assert_eq!(order_book(&[2, 0, 5]), vec![0, 0, 0, 0, 0, 0, 0, 0]);
        // rejected order doesn't consume id: bad limit, then limit id1, cancel 1
        assert_eq!(
            order_book(&[1, 2, 100, 10, 1, 0, 100, 10, 3, 1, 3, 1]),
            vec![0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 0]
        );
        // priority: sells id1 5@10, id2 5@10; modify id1 up to 6 -> loses priority; market buy 5 hits id2
        assert_eq!(
            order_book(&[1, 1, 10, 5, 1, 1, 10, 5, 4, 1, 6, 2, 0, 5, 3, 2, 3, 1]),
            vec![1, 5, 50, 0, 0, 0, 0, 1, 1, 1, 1, 0, 1]
        );
        // modify down keeps priority
        assert_eq!(
            order_book(&[1, 1, 10, 5, 1, 1, 10, 5, 4, 1, 3, 2, 0, 3, 3, 1]),
            vec![1, 3, 30, 0, 10, 0, 5, 1, 1, 1, 1, 0]
        );
        // IOC partial: sells 3@10, 3@12; IOC buy 10@11 -> trade 3@10, rest dropped
        assert_eq!(
            order_book(&[1, 1, 10, 3, 1, 1, 12, 3, 5, 0, 11, 10, 3, 3]),
            vec![1, 3, 30, 0, 12, 0, 3, 1, 1, 1, 0]
        );
        // market sweeps multiple levels and rest dropped
        assert_eq!(
            order_book(&[1, 0, 10, 3, 1, 0, 12, 3, 2, 1, 10]),
            vec![2, 6, 66, 0, 0, 0, 0, 1, 1, 1]
        );
        // modify invalid qty / nonexistent
        assert_eq!(
            order_book(&[1, 0, 10, 3, 4, 1, 0, 4, 2, 5, 4, 1, 3]),
            vec![0, 0, 0, 10, 0, 3, 0, 1, 0, 0, 1]
        );
        // bad price
        assert_eq!(order_book(&[1, 0, 1000001, 3, 5, 0, 0, 3]), vec![0, 0, 0, 0, 0, 0, 0, 0, 0]);
        // big values
        assert_eq!(
            order_book(&[1, 1, 1000000, 1000000000, 4, 1, 1000000000, 2, 0, 1000000000]),
            vec![1, 1000000000, 1000000000000000, 0, 0, 0, 0, 1, 1, 1]
        );
        assert_eq!(order_book(&[3, -10000000000]), vec![0, 0, 0, 0, 0, 0, 0, 0]);
    }
}
