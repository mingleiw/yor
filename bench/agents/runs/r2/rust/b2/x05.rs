fn b64_val(c: i64) -> Option<u32> {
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
    let bad = vec![-1i64];
    let n = s.len();
    if n % 4 != 0 {
        return bad;
    }
    let mut out: Vec<i64> = Vec::with_capacity(n / 4 * 3);
    let groups = n / 4;
    for g in 0..groups {
        let grp = &s[g * 4..g * 4 + 4];
        let last = g + 1 == groups;
        // count padding
        let pad = if grp[3] == 61 {
            if grp[2] == 61 { 2 } else { 1 }
        } else {
            0
        };
        if pad > 0 && !last {
            return bad;
        }
        let data = 4 - pad;
        let mut v: u32 = 0;
        for i in 0..4 {
            if i < data {
                match b64_val(grp[i]) {
                    Some(x) => v = (v << 6) | x,
                    None => return bad,
                }
            } else {
                // padding position, must be '=' (guaranteed by pad computation)
                if grp[i] != 61 {
                    return bad;
                }
                v <<= 6;
            }
        }
        match pad {
            0 => {
                out.push(((v >> 16) & 0xff) as i64);
                out.push(((v >> 8) & 0xff) as i64);
                out.push((v & 0xff) as i64);
            }
            1 => {
                if v & 0xff != 0 {
                    return bad;
                }
                out.push(((v >> 16) & 0xff) as i64);
                out.push(((v >> 8) & 0xff) as i64);
            }
            _ => {
                if v & 0xffff != 0 {
                    return bad;
                }
                out.push(((v >> 16) & 0xff) as i64);
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn a(s: &str) -> Vec<i64> { s.bytes().map(|b| b as i64).collect() }
    #[test]
    fn t() {
        assert_eq!(b64(&a("")), Vec::<i64>::new());
        assert_eq!(b64(&a("Zg==")), vec![102]);
        assert_eq!(b64(&a("Zh==")), vec![-1]);
        assert_eq!(b64(&a("Zm8=")), vec![102, 111]);
        assert_eq!(b64(&a("Zm9=")), vec![-1]);
        assert_eq!(b64(&a("Zm9v")), vec![102, 111, 111]);
        assert_eq!(b64(&a("Zm9vYmFy")), vec![102, 111, 111, 98, 97, 114]);
        assert_eq!(b64(&a("Zg==Zg==")), vec![-1]);
        assert_eq!(b64(&a("Z===")), vec![-1]);
        assert_eq!(b64(&a("====")), vec![-1]);
        assert_eq!(b64(&a("Zg=a")), vec![-1]);
        assert_eq!(b64(&a("Zm9")), vec![-1]);
        assert_eq!(b64(&a("Zm 9")), vec![-1]);
        assert_eq!(b64(&a("+/+/")), vec![251, 255, 191]);
        assert_eq!(b64(&a("AAAA")), vec![0, 0, 0]);
    }
}
