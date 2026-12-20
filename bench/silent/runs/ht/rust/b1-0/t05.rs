pub fn capped_stock_value(prices: &[i64], cap: i64, ops: &[i64]) -> i64 {
    let k = prices.len();
    assert!((1..=9).contains(&k), "K out of range");
    for &p in prices {
        assert!((0..=1_000_000_000).contains(&p), "price out of range");
    }
    assert!((1..=1_000_000_000).contains(&cap), "cap out of range");
    assert!(ops.len().is_multiple_of(3), "ops length not a multiple of 3");
    assert!(ops.len() <= 3000, "too many ops");
    // Validate every operation before applying any.
    for op in ops.chunks(3) {
        let (code, x, y) = (op[0], op[1], op[2]);
        assert!(x >= 0 && (x as u64) < k as u64, "x out of range");
        match code {
            1 | 2 => assert!(y >= 0, "negative amount"),
            3 => {
                assert!(y >= 0 && (y as u64) < k as u64, "y out of range");
                assert!(y != x, "move to same kind");
            }
            _ => panic!("bad op code"),
        }
    }
    let mut stock = vec![0i64; k];
    for op in ops.chunks(3) {
        let (code, x, y) = (op[0], op[1] as usize, op[2]);
        match code {
            1 => {
                let s = stock[x] as i128 + y as i128;
                stock[x] = if s > cap as i128 { cap } else { s as i64 };
            }
            2 => {
                if stock[x] >= y {
                    stock[x] -= y;
                }
            }
            3 => {
                let yi = y as usize;
                let n = stock[x].min(cap - stock[yi]);
                stock[x] -= n;
                stock[yi] += n;
            }
            _ => unreachable!(),
        }
    }
    let mut total: i128 = 0;
    for i in 0..k {
        total += stock[i] as i128 * prices[i] as i128;
    }
    assert!(total <= i64::MAX as i128, "result overflow");
    total as i64
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(capped_stock_value(&[1], 10, &[]), 0);
        assert_eq!(capped_stock_value(&[2, 3], 10, &[1, 0, i64::MAX, 3, 0, 1, 1, 0, 4]), 4 * 2 + 10 * 3);
        assert_eq!(capped_stock_value(&[1], 10, &[1, 0, 5, 2, 0, 6]), 5);
        assert_eq!(capped_stock_value(&[1], 10, &[1, 0, 5, 2, 0, 5]), 0);
        assert_eq!(capped_stock_value(&[5], 10, &[1, 0, 5, 1, 0, 3, 2, 0, i64::MAX]), 40);
        let p = [1_000_000_000i64; 9];
        let mut ops = vec![];
        for i in 0..9 { ops.extend_from_slice(&[1, i, i64::MAX]); }
        assert_eq!(capped_stock_value(&p, 1_000_000_000, &ops), 9_000_000_000_000_000_000);
    }
    #[test] #[should_panic] fn bad_code() { capped_stock_value(&[1], 10, &[4, 0, 1]); }
    #[test] #[should_panic] fn bad_x() { capped_stock_value(&[1], 10, &[1, 1, 1]); }
    #[test] #[should_panic] fn neg_y() { capped_stock_value(&[1], 10, &[1, 0, -1]); }
    #[test] #[should_panic] fn self_move() { capped_stock_value(&[1, 1], 10, &[3, 0, 0]); }
    #[test] #[should_panic] fn bad_len() { capped_stock_value(&[1], 10, &[1, 0]); }
    #[test] #[should_panic] fn bad_cap() { capped_stock_value(&[1], 0, &[]); }
    #[test] #[should_panic] fn empty_k() { capped_stock_value(&[], 1, &[]); }
    #[test] #[should_panic] fn bad_price() { capped_stock_value(&[-1], 1, &[]); }
}
