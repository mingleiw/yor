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
    let n = s.len();
    if n % 4 != 0 {
        return vec![-1];
    }
    let groups = n / 4;
    let mut out = Vec::new();
    for g in 0..groups {
        let q = &s[g * 4..g * 4 + 4];
        let last = g + 1 == groups;
        let pad = if last && q[3] == 61 {
            if q[2] == 61 { 2 } else { 1 }
        } else {
            0
        };
        let mut v = [0u32; 4];
        for i in 0..4 - pad {
            match b64val(q[i]) {
                Some(x) => v[i] = x,
                None => return vec![-1],
            }
        }
        let bits = (v[0] << 18) | (v[1] << 12) | (v[2] << 6) | v[3];
        match pad {
            0 => {
                out.push(((bits >> 16) & 255) as i64);
                out.push(((bits >> 8) & 255) as i64);
                out.push((bits & 255) as i64);
            }
            1 => {
                if v[2] & 3 != 0 {
                    return vec![-1];
                }
                out.push(((bits >> 16) & 255) as i64);
                out.push(((bits >> 8) & 255) as i64);
            }
            _ => {
                if v[1] & 15 != 0 {
                    return vec![-1];
                }
                out.push(((bits >> 16) & 255) as i64);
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
    #[test]
    fn t() {
        assert_eq!(d(""), Vec::<i64>::new());
        assert_eq!(d("Zg=="), vec![102]);
        assert_eq!(d("Zh=="), vec![-1]);
        assert_eq!(d("Zm8="), vec![102, 111]);
        assert_eq!(d("Zm9="), vec![-1]);
        assert_eq!(d("Zm9v"), vec![102, 111, 111]);
        assert_eq!(d("Zm9vYmFy"), vec![102, 111, 111, 98, 97, 114]);
        assert_eq!(d("Zg="), vec![-1]);
        assert_eq!(d("Z==="), vec![-1]);
        assert_eq!(d("===="), vec![-1]);
        assert_eq!(d("Zg==Zg=="), vec![-1]);
        assert_eq!(d("Zg=a"), vec![-1]);
        assert_eq!(d("Zm 9"), vec![-1]);
        assert_eq!(d("////"), vec![255, 255, 255]);
        assert_eq!(d("+/+/"), vec![251, 255, 191]);
        assert_eq!(d("AA=="), vec![0]);
    }
}
