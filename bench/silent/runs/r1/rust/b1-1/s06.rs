pub fn ledger(n: i64, cap: i64, ops: &[i64]) -> Vec<i64> {
    assert!((1..=16).contains(&n), "n must be in 1..=16");
    assert!(cap >= 0, "cap must be >= 0");
    assert!(ops.len() % 3 == 0, "len(ops) must be a multiple of 3");
    assert!(ops.len() <= 1500, "len(ops) must be <= 1500");
    for t in ops.chunks(3) {
        let (op, x, y) = (t[0], t[1], t[2]);
        assert!((1..=4).contains(&op), "op must be 1..=4");
        assert!(x >= 0 && x < n, "x out of range");
        match op {
            1 | 2 => assert!(y >= 1, "amount must be >= 1"),
            3 => assert!(y >= 0 && y < n, "y out of range"),
            _ => assert!(y == 0, "freeze needs y == 0"),
        }
    }
    let nu = n as usize;
    let mut bal = vec![0i64; nu];
    let mut frozen = vec![false; nu];
    let mut rejected: i64 = 0;
    let cap128 = cap as i128;
    for t in ops.chunks(3) {
        let (op, x, y) = (t[0], t[1] as usize, t[2]);
        let ok = match op {
            1 => {
                let nb = bal[x] as i128 + y as i128;
                if frozen[x] || nb > cap128 { false } else { bal[x] = nb as i64; true }
            }
            2 => {
                if frozen[x] || bal[x] < y { false } else { bal[x] -= y; true }
            }
            3 => {
                let yu = y as usize;
                let amt = bal[x].div_euclid(2);
                if x == yu || frozen[x] || frozen[yu] || amt == 0
                    || bal[yu] as i128 + amt as i128 > cap128
                {
                    false
                } else {
                    bal[x] -= amt;
                    bal[yu] += amt;
                    true
                }
            }
            _ => {
                if frozen[x] { false } else { frozen[x] = true; true }
            }
        };
        if !ok { rejected += 1; }
    }
    let mut out = bal;
    out.push(rejected);
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    const MX: i64 = i64::MAX;
    #[test]
    fn basic() {
        assert_eq!(ledger(1, 0, &[]), vec![0, 0]);
        assert_eq!(ledger(2, 10, &[1, 0, 5, 1, 0, 6, 2, 0, 6, 3, 0, 1]), vec![3, 2, 2]);
        assert_eq!(ledger(2, MX, &[1, 0, MX, 1, 0, 1, 1, 1, MX, 3, 0, 1]), vec![MX, MX, 2]);
        assert_eq!(ledger(2, MX, &[1, 0, MX, 3, 0, 1, 3, 1, 0]), vec![MX / 2 + 1 + (MX / 2) / 2, (MX / 2) - (MX / 2) / 2, 0]);
        assert_eq!(ledger(2, 10, &[1, 0, 1, 3, 0, 1, 3, 0, 0, 4, 0, 0, 4, 0, 0, 1, 0, 1, 2, 0, 1]), vec![1, 0, 5]);
        assert_eq!(ledger(2, 10, &[1, 0, 4, 4, 1, 0, 3, 0, 1]), vec![4, 0, 1]);
    }
    #[test] #[should_panic] fn n0() { ledger(0, 1, &[]); }
    #[test] #[should_panic] fn n17() { ledger(17, 1, &[]); }
    #[test] #[should_panic] fn capneg() { ledger(1, -1, &[]); }
    #[test] #[should_panic] fn len() { ledger(1, 1, &[1, 0]); }
    #[test] #[should_panic] fn badop() { ledger(1, 1, &[5, 0, 0]); }
    #[test] #[should_panic] fn badx() { ledger(1, 1, &[1, 1, 1]); }
    #[test] #[should_panic] fn depzero() { ledger(1, 1, &[1, 0, 0]); }
    #[test] #[should_panic] fn freezey() { ledger(1, 1, &[4, 0, 1]); }
    #[test] #[should_panic] fn trany() { ledger(2, 1, &[3, 0, 2]); }
    #[test] #[should_panic] fn late() { ledger(2, 1, &[1, 0, 1, 2, 0, -3]); }
}
