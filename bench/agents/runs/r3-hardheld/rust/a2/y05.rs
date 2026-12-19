pub fn b32(s: &[i64]) -> Vec<i64> {
    fn val(c: i64) -> Option<u64> {
        if (65..=90).contains(&c) {
            Some((c - 65) as u64)
        } else if (50..=55).contains(&c) {
            Some((c - 50 + 26) as u64)
        } else {
            None
        }
    }
    let invalid = vec![-1];
    let n = s.len();
    if n % 8 != 0 {
        return invalid;
    }
    let mut out = Vec::new();
    let groups = n / 8;
    for g in 0..groups {
        let grp = &s[g * 8..g * 8 + 8];
        let last = g + 1 == groups;
        // count non-padding prefix
        let mut k = 0;
        while k < 8 && grp[k] != 61 {
            k += 1;
        }
        // rest must be all '='
        for &c in &grp[k..] {
            if c != 61 {
                return invalid;
            }
        }
        if k < 8 && !last {
            return invalid;
        }
        let nbytes = match k {
            8 => 5,
            7 => 4,
            5 => 3,
            4 => 2,
            2 => 1,
            _ => return invalid,
        };
        let mut bits: u64 = 0;
        for &c in &grp[..k] {
            match val(c) {
                Some(v) => bits = (bits << 5) | v,
                None => return invalid,
            }
        }
        let total_bits = 5 * k;
        let used = 8 * nbytes;
        let unused = total_bits - used;
        if unused > 0 && bits & ((1u64 << unused) - 1) != 0 {
            return invalid;
        }
        bits >>= unused;
        for i in (0..nbytes).rev() {
            out.push(((bits >> (8 * i)) & 0xff) as i64);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn d(s: &str) -> Vec<i64> {
        b32(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    fn b(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }
    #[test]
    fn t() {
        assert_eq!(d(""), Vec::<i64>::new());
        assert_eq!(d("MY======"), b("f"));
        assert_eq!(d("MZ======"), vec![-1]);
        assert_eq!(d("MZXQ===="), b("fo"));
        assert_eq!(d("MZXW6==="), b("foo"));
        assert_eq!(d("MZXW6YQ="), b("foob"));
        assert_eq!(d("MZXW6YTB"), b("fooba"));
        assert_eq!(d("MZXW6YTBOI======"), b("foobar"));
        assert_eq!(d("MZXW6YTBOI====="), vec![-1]);
        assert_eq!(d("MY======MY======"), vec![-1]);
        assert_eq!(d("M======="), vec![-1]);
        assert_eq!(d("MZX====="), vec![-1]);
        assert_eq!(d("MZXW6Y=="), vec![-1]);
        assert_eq!(d("========"), vec![-1]);
        assert_eq!(d("MY=====A"), vec![-1]);
        assert_eq!(d("my======"), vec![-1]);
        assert_eq!(d("M1======"), vec![-1]);
        assert_eq!(d("77777777"), vec![255; 5]);
        assert_eq!(d("AAAAAAAA"), vec![0; 5]);
        assert_eq!(d("MZXW6YQ9"), vec![-1]);
    }
}
