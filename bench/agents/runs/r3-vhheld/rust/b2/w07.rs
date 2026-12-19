struct Resting {
    id: i64,
    side: i64,
    price: i64,
    qty: i64,
    prio: u64,
}

enum Cmd {
    Limit(i64, i64, i64),
    Market(i64, i64),
    Cancel(i64),
    Modify(i64, i64),
    Ioc(i64, i64, i64),
}

fn parse(ops: &[i64]) -> Option<Vec<Cmd>> {
    let mut cmds = Vec::new();
    let mut i = 0;
    let n = ops.len();
    while i < n {
        let need = match ops[i] {
            1 | 5 => 3,
            2 | 4 => 2,
            3 => 1,
            _ => return None,
        };
        if i + need >= n {
            return None;
        }
        let a = &ops[i + 1..=i + need];
        cmds.push(match ops[i] {
            1 => Cmd::Limit(a[0], a[1], a[2]),
            2 => Cmd::Market(a[0], a[1]),
            3 => Cmd::Cancel(a[0]),
            4 => Cmd::Modify(a[0], a[1]),
            _ => Cmd::Ioc(a[0], a[1], a[2]),
        });
        i += need + 1;
    }
    Some(cmds)
}

const MAXQ: i64 = 1_000_000_000;
const MAXP: i64 = 1_000_000;

pub fn order_book(ops: &[i64]) -> Vec<i64> {
    let cmds = match parse(ops) {
        Some(c) => c,
        None => return vec![-1],
    };
    let mut book: Vec<Resting> = Vec::new();
    let mut next_id: i64 = 1;
    let mut next_prio: u64 = 0;
    let mut trades: i64 = 0;
    let mut tq: i128 = 0;
    let mut tv: i128 = 0;
    let mut statuses: Vec<i64> = Vec::new();

    for cmd in &cmds {
        // (side, price limit or None for market, qty, rests)
        let order: Option<(i64, Option<i64>, i64, bool)> = match *cmd {
            Cmd::Limit(side, price, qty) | Cmd::Ioc(side, price, qty) => {
                if !(side == 0 || side == 1) || !(1..=MAXQ).contains(&qty) || !(1..=MAXP).contains(&price) {
                    statuses.push(0);
                    continue;
                }
                Some((side, Some(price), qty, matches!(cmd, Cmd::Limit(..))))
            }
            Cmd::Market(side, qty) => {
                if !(side == 0 || side == 1) || !(1..=MAXQ).contains(&qty) {
                    statuses.push(0);
                    continue;
                }
                if !book.iter().any(|o| o.side != side) {
                    statuses.push(0);
                    continue;
                }
                Some((side, None, qty, false))
            }
            Cmd::Cancel(id) => {
                if let Some(pos) = book.iter().position(|o| o.id == id) {
                    book.remove(pos);
                    statuses.push(1);
                } else {
                    statuses.push(0);
                }
                None
            }
            Cmd::Modify(id, qty) => {
                let pos = book.iter().position(|o| o.id == id);
                match pos {
                    Some(p) if (1..=MAXQ).contains(&qty) => {
                        let o = &mut book[p];
                        if qty > o.qty {
                            o.prio = next_prio;
                            next_prio += 1;
                        }
                        o.qty = qty;
                        statuses.push(1);
                    }
                    _ => statuses.push(0),
                }
                None
            }
        };
        let (side, limit, mut qty, rests) = match order {
            Some(o) => o,
            None => continue,
        };
        statuses.push(1);
        let id = next_id;
        next_id += 1;
        while qty > 0 {
            // find best opposite
            let mut best: Option<usize> = None;
            for (i, o) in book.iter().enumerate() {
                if o.side == side {
                    continue;
                }
                best = match best {
                    None => Some(i),
                    Some(j) => {
                        let b = &book[j];
                        let better = if side == 0 {
                            o.price < b.price || (o.price == b.price && o.prio < b.prio)
                        } else {
                            o.price > b.price || (o.price == b.price && o.prio < b.prio)
                        };
                        if better { Some(i) } else { Some(j) }
                    }
                };
            }
            let bi = match best {
                Some(b) => b,
                None => break,
            };
            let rp = book[bi].price;
            if let Some(lp) = limit {
                if (side == 0 && rp > lp) || (side == 1 && rp < lp) {
                    break;
                }
            }
            let t = qty.min(book[bi].qty);
            trades += 1;
            tq += t as i128;
            tv += (t as i128) * (rp as i128);
            qty -= t;
            book[bi].qty -= t;
            if book[bi].qty == 0 {
                book.remove(bi);
            }
        }
        if qty > 0 && rests {
            book.push(Resting { id, side, price: limit.unwrap(), qty, prio: next_prio });
            next_prio += 1;
        }
    }

    let bb = book.iter().filter(|o| o.side == 0).map(|o| o.price).max().unwrap_or(0);
    let ba = book.iter().filter(|o| o.side == 1).map(|o| o.price).min().unwrap_or(0);
    let bq: i128 = book.iter().filter(|o| o.side == 0).map(|o| o.qty as i128).sum();
    let aq: i128 = book.iter().filter(|o| o.side == 1).map(|o| o.qty as i128).sum();
    let mut res = vec![trades, tq as i64, tv as i64, bb, ba, bq as i64, aq as i64];
    res.extend(statuses);
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(order_book(&[]), vec![0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(order_book(&[1, 0, 5]), vec![-1]);
        assert_eq!(order_book(&[6]), vec![-1]);
        assert_eq!(order_book(&[3, 1, 0]), vec![-1]);
        // sell 10@100, sell 5@99, buy limit 12 @100 -> trades 5@99, 7@100
        assert_eq!(
            order_book(&[1, 1, 100, 10, 1, 1, 99, 5, 1, 0, 100, 12]),
            vec![2, 12, 5 * 99 + 7 * 100, 0, 100, 0, 3, 1, 1, 1]
        );
        // market with empty book rejected
        assert_eq!(order_book(&[2, 0, 5]), vec![0, 0, 0, 0, 0, 0, 0, 0]);
        // ids: rejected doesn't consume. order 1 sell@10 q5; reject; order2 buy@5 q3; cancel 2; cancel 3
        assert_eq!(
            order_book(&[1, 1, 10, 5, 1, 2, 10, 5, 1, 0, 5, 3, 3, 2, 3, 3]),
            vec![0, 0, 0, 0, 10, 0, 5, 1, 0, 1, 1, 0]
        );
        // modify priority: s1 q5@10 (id1), s2 q5@10 (id2), modify 1 to 6 -> loses priority; market buy 5 hits id2
        assert_eq!(
            order_book(&[1, 1, 10, 5, 1, 1, 10, 5, 4, 1, 6, 2, 0, 5, 3, 2]),
            vec![1, 5, 50, 0, 10, 0, 6, 1, 1, 1, 1, 0]
        );
        // IOC rest dropped, cancel IOC id rejected
        assert_eq!(
            order_book(&[1, 1, 10, 5, 5, 0, 10, 8, 3, 2]),
            vec![1, 5, 50, 0, 0, 0, 0, 1, 1, 0]
        );
        // limit sell crossing buy at resting price
        assert_eq!(
            order_book(&[1, 0, 50, 4, 1, 1, 40, 6]),
            vec![1, 4, 200, 0, 40, 0, 2, 1, 1]
        );
    }
}
