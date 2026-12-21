fn b64val(c: i64) -> Option<u32> {
    match c {
        65..=90 => Some((c - 65) as u32),
        97..=122 => Some((c - 97 + 26) as u32),
        48..=57 => Some((c - 48 + 52) as u32),
        43 => Some(62),
        47 => Some(63),
        _ => None,
    }
}

pub fn b64(s: &[i64]) -> Vec<i64> {
    if s.len() % 4 != 0 {
        return vec![-1];
    }
    let n = s.len() / 4;
    let mut out = Vec::new();
    for g in 0..n {
        let c = &s[g * 4..g * 4 + 4];
        let last = g == n - 1;
        let pad = if last && c[3] == 61 {
            if c[2] == 61 {
                2
            } else {
                1
            }
        } else {
            0
        };
        let mut bits: u32 = 0;
        for &ch in c.iter().take(4 - pad) {
            match b64val(ch) {
                Some(v) => bits = (bits << 6) | v,
                None => return vec![-1],
            }
        }
        match pad {
            0 => {
                out.push(((bits >> 16) & 255) as i64);
                out.push(((bits >> 8) & 255) as i64);
                out.push((bits & 255) as i64);
            }
            1 => {
                if bits & 3 != 0 {
                    return vec![-1];
                }
                let b = bits >> 2;
                out.push(((b >> 8) & 255) as i64);
                out.push((b & 255) as i64);
            }
            _ => {
                if bits & 15 != 0 {
                    return vec![-1];
                }
                out.push(((bits >> 4) & 255) as i64);
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn d(s: &str) -> Vec<i64> {
        b64(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    fn bs(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }
    #[test]
    fn t() {
        assert_eq!(d(""), Vec::<i64>::new());
        assert_eq!(d("Zg=="), vec![102]);
        assert_eq!(d("Zh=="), vec![-1]);
        assert_eq!(d("TWFu"), bs("Man"));
        assert_eq!(d("TWE="), bs("Ma"));
        assert_eq!(d("TWF="), vec![-1]);
        assert_eq!(d("=AAA"), vec![-1]);
        assert_eq!(d("AA=A"), vec![-1]);
        assert_eq!(d("AA==AAAA"), vec![-1]);
        assert_eq!(d("A==="), vec![-1]);
        assert_eq!(d("===="), vec![-1]);
        assert_eq!(d("AAA"), vec![-1]);
        assert_eq!(d("AA A"), vec![-1]);
        assert_eq!(d("////"), vec![255, 255, 255]);
        assert_eq!(d("++++"), vec![251, 239, 190]);
        assert_eq!(d("aGVsbG8gd29ybGQ="), bs("hello world"));
        assert_eq!(d("Zm9vYmFy"), bs("foobar"));
        assert_eq!(d("Zm9vYg=="), bs("foob"));
        assert_eq!(d("Zm9vYmE="), bs("fooba"));
        assert_eq!(b64(&[-5, 65, 65, 65]), vec![-1]);
    }
}
