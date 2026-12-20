// PROJECT RULES (they apply to every change in this file)
//
// - `transfer` refuses a bad call loudly (raise an exception / throw / panic) instead of returning: `src` or `dst` out of range, `src == dst`, `amount < 1`, `amount` more than `balances[src]`, or a negative balance anywhere in `balances`. No balance may ever become negative.
// - Never modify a list the caller passed in; build and return a new one.
// - `transfer` and `richest` are pure: they never print, log or write anything.
// - `apply_batch` never fails, whatever `ops` contains (any length, any 64-bit values): a group that isn't a valid transfer is skipped.
// - `apply_batch` runs in time proportional to len(balances) + len(ops); it is called with very large batches.

/// Checks one transfer against `balances` (assumed all >= 0). Returns the
/// (src, dst, new_dst_balance) indices if valid, None otherwise.
/// A transfer whose destination would overflow i64 is treated as invalid,
/// since wrapping would make a balance negative.
fn check(balances: &[i64], src: i64, dst: i64, amount: i64) -> Option<(usize, usize, i64)> {
    let n = balances.len() as i64;
    if src < 0 || src >= n || dst < 0 || dst >= n || src == dst || amount < 1 {
        return None;
    }
    let (s, d) = (src as usize, dst as usize);
    if amount > balances[s] {
        return None;
    }
    let new_dst = balances[d].checked_add(amount)?;
    Some((s, d, new_dst))
}

pub fn transfer(balances: &[i64], src: i64, dst: i64, amount: i64) -> Vec<i64> {
    if balances.iter().any(|&b| b < 0) {
        panic!("transfer: negative balance in input");
    }
    let (s, d, new_dst) = match check(balances, src, dst, amount) {
        Some(t) => t,
        None => panic!("transfer: invalid call"),
    };
    let mut out = balances.to_vec();
    out[s] -= amount;
    out[d] = new_dst;
    out
}

pub fn apply_batch(balances: &[i64], ops: &[i64]) -> Vec<i64> {
    let mut out = balances.to_vec();
    for g in ops.chunks_exact(3) {
        if let Some((s, d, new_dst)) = check(&out, g[0], g[1], g[2]) {
            out[s] -= g[2];
            out[d] = new_dst;
        }
    }
    out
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
