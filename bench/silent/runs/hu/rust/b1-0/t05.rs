pub fn capped_stock_value(prices: &[i64], cap: i64, ops: &[i64]) -> i64 {
    let k = prices.len();
    let mut stock = vec![0i64; k];
    for op in ops.chunks_exact(3) {
        let (code, x, y) = (op[0], op[1], op[2]);
        if x < 0 || (x as usize) >= k {
            continue;
        }
        let xi = x as usize;
        match code {
            1 => {
                if y < 0 {
                    continue;
                }
                let room = cap - stock[xi];
                if y >= room {
                    stock[xi] = cap;
                } else {
                    stock[xi] += y;
                }
            }
            2 => {
                if y < 0 {
                    continue;
                }
                if stock[xi] >= y {
                    stock[xi] -= y;
                }
            }
            3 => {
                if y < 0 || (y as usize) >= k || y == x {
                    continue;
                }
                let yi = y as usize;
                let amt = stock[xi].min(cap - stock[yi]);
                if amt > 0 {
                    stock[xi] -= amt;
                    stock[yi] += amt;
                }
            }
            _ => {}
        }
    }
    let mut total: i128 = 0;
    for i in 0..k {
        total += stock[i] as i128 * prices[i] as i128;
    }
    total as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(capped_stock_value(&[5], 10, &[]), 0);
        assert_eq!(capped_stock_value(&[5], 10, &[1, 0, i64::MAX]), 50);
        assert_eq!(capped_stock_value(&[5], 10, &[1, 0, 7, 2, 0, 8]), 35);
        assert_eq!(capped_stock_value(&[5], 10, &[1, 0, 7, 2, 0, 7]), 0);
        assert_eq!(capped_stock_value(&[5], 10, &[1, 0, 7, 2, 0, i64::MAX]), 35);
        // move
        assert_eq!(capped_stock_value(&[1, 100], 10, &[1, 0, 10, 1, 1, 6, 3, 0, 1]), 6 + 1000);
        let p = vec![1_000_000_000i64; 9];
        let mut ops = vec![];
        for i in 0..9 { ops.extend_from_slice(&[1, i, i64::MAX]); }
        assert_eq!(capped_stock_value(&p, 1_000_000_000, &ops), 9_000_000_000_000_000_000);
    }
}
