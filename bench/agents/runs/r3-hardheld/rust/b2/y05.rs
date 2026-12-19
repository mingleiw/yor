fn b32_val(c: i64) -> Option<u64> {
    if (65..=90).contains(&c) {
        Some((c - 65) as u64)
    } else if (50..=55).contains(&c) {
        Some((c - 50 + 26) as u64)
    } else {
        None
    }
}

pub fn b32(s: &[i64]) -> Vec<i64> {
    let bad = vec![-1i64];
    if s.len() % 8 != 0 {
        return bad;
    }
    let ngroups = s.len() / 8;
    let mut out: Vec<i64> = Vec::new();
    for g in 0..ngroups {
        let grp = &s[g * 8..g * 8 + 8];
        // number of leading non-padding characters
        let mut k = 0usize;
        while k < 8 && grp[k] != 61 {
            k += 1;
        }
        // everything after k must be '='
        for &c in &grp[k..] {
            if c != 61 {
                return bad;
            }
        }
        let is_last = g + 1 == ngroups;
        let nbytes = match k {
            8 => 5usize,
            7 => 4,
            5 => 3,
            4 => 2,
            2 => 1,
            _ => return bad,
        };
        if k != 8 && !is_last {
            return bad;
        }
        let mut acc: u64 = 0;
        for &c in &grp[..k] {
            match b32_val(c) {
                Some(v) => acc = (acc << 5) | v,
                None => return bad,
            }
        }
        let bits = 5 * k;
        let used = 8 * nbytes;
        let unused = bits - used;
        if unused > 0 && (acc & ((1u64 << unused) - 1)) != 0 {
            return bad;
        }
        let data = acc >> unused;
        for i in (0..nbytes).rev() {
            out.push(((data >> (8 * i)) & 0xff) as i64);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn a(x: &str) -> Vec<i64> { x.bytes().map(|b| b as i64).collect() }
    #[test]
    fn t() {
        assert_eq!(b32(&a("")), Vec::<i64>::new());
        assert_eq!(b32(&a("MY======")), a("f"));
        assert_eq!(b32(&a("MZ======")), vec![-1]);
        assert_eq!(b32(&a("MZXQ====")), a("fo"));
        assert_eq!(b32(&a("MZXW6===")), a("foo"));
        assert_eq!(b32(&a("MZXW6YQ=")), a("foob"));
        assert_eq!(b32(&a("MZXW6YTB")), a("fooba"));
        assert_eq!(b32(&a("MZXW6YTBOI======")), a("foobar"));
        assert_eq!(b32(&a("MY======MZXW6YTB")), vec![-1]);
        assert_eq!(b32(&a("mzxw6ytb")), vec![-1]);
        assert_eq!(b32(&a("MZX=====")), vec![-1]);
        assert_eq!(b32(&a("========")), vec![-1]);
        assert_eq!(b32(&a("M=======")), vec![-1]);
        assert_eq!(b32(&a("MY=====A")), vec![-1]);
        assert_eq!(b32(&a("MZXW6YT1")), vec![-1]);
        assert_eq!(b32(&a("MZXW6YT")), vec![-1]);
        assert_eq!(b32(&a("77777777")), vec![255;5]);
    }
}
