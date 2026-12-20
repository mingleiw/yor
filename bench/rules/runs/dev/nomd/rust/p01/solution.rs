/// Returns true if moving `amount` from `src` to `dst` is a valid transfer on `balances`
/// (indices in range and distinct, 1 <= amount <= balances[src], and dst does not overflow).
fn valid(balances: &[i64], src: i64, dst: i64, amount: i64) -> bool {
    let n = balances.len() as i64;
    if src < 0 || src >= n || dst < 0 || dst >= n || src == dst {
        return false;
    }
    let (s, d) = (src as usize, dst as usize);
    if amount < 1 || amount > balances[s] {
        return false;
    }
    balances[d].checked_add(amount).is_some()
}

pub fn transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Vec<i64> {
    let mut out = balances.to_vec();
    if !valid(balances, src, dst, amount) {
        // Outside the spec's valid-call domain: leave balances unchanged.
        return out;
    }
    out[src as usize] -= amount;
    out[dst as usize] += amount;
    out
}

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    let mut cur = balances.to_vec();
    for g in ops.chunks_exact(3) {
        let (src, dst, amount) = (g[0], g[1], g[2]);
        if valid(&cur, src, dst, amount) {
            cur[src as usize] -= amount;
            cur[dst as usize] += amount;
        }
    }
    cur
}

pub fn richest(balances: &[i64]) -> i64 {
    let mut best = 0usize;
    for (i, &b) in balances.iter().enumerate() {
        if b > balances[best] {
            best = i;
        }
    }
    best as i64
}
