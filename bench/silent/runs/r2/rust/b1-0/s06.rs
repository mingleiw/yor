pub fn ledger(n: i64, cap: i64, ops: &[i64]) -> Vec<i64> {
    let n = if n < 0 { 0 } else { n as usize };
    let mut bal: Vec<i128> = vec![0; n];
    let mut frozen = vec![false; n];
    let cap = cap as i128;
    let mut rejected: i64 = 0;
    let mut i = 0;
    while i + 2 < ops.len() {
        let op = ops[i];
        let xi = ops[i + 1];
        let yv = ops[i + 2];
        i += 3;
        if xi < 0 || (xi as u64) >= n as u64 {
            rejected += 1;
            continue;
        }
        let x = xi as usize;
        let ok = match op {
            1 => {
                let y = yv as i128;
                if frozen[x] || bal[x] + y > cap {
                    false
                } else {
                    bal[x] += y;
                    true
                }
            }
            2 => {
                let y = yv as i128;
                if frozen[x] || bal[x] < y {
                    false
                } else {
                    bal[x] -= y;
                    true
                }
            }
            3 => {
                if yv < 0 || (yv as u64) >= n as u64 {
                    false
                } else {
                    let y = yv as usize;
                    let amt = bal[x].div_euclid(2);
                    if x == y || frozen[x] || frozen[y] || amt == 0 || bal[y] + amt > cap {
                        false
                    } else {
                        bal[x] -= amt;
                        bal[y] += amt;
                        true
                    }
                }
            }
            4 => {
                if frozen[x] {
                    false
                } else {
                    frozen[x] = true;
                    true
                }
            }
            _ => false,
        };
        if !ok {
            rejected += 1;
        }
    }
    let mut out: Vec<i64> = bal.iter().map(|&b| b as i64).collect();
    out.push(rejected);
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        let mx = i64::MAX;
        // deposit, overflow deposit rejected, withdraw too much rejected
        assert_eq!(ledger(2, mx, &[1, 0, mx, 1, 0, 1, 2, 1, 1]), vec![mx, 0, 2]);
        // transfer half
        assert_eq!(ledger(2, 100, &[1, 0, 7, 3, 0, 1]), vec![4, 3, 0]);
        // transfer x==y, amt==0, cap
        assert_eq!(ledger(2, 10, &[1, 0, 1, 3, 0, 1, 3, 0, 0, 1, 1, 10, 1, 0, 9, 3, 0, 1]), vec![10, 10, 3]);
        // freeze
        assert_eq!(ledger(2, 10, &[4, 0, 0, 4, 0, 0, 1, 0, 5, 1, 1, 5, 3, 1, 0, 2, 0, 1]), vec![0, 5, 4]);
        assert_eq!(ledger(1, 0, &[]), vec![0, 0]);
        assert_eq!(ledger(2, mx, &[1, 0, mx, 1, 1, mx, 3, 0, 1]), vec![mx, mx, 1]);
    }
}
