fn parse_group(g: &[i64]) -> Option<i64> {
    if g.is_empty() || g.len() > 4 {
        return None;
    }
    let mut v: i64 = 0;
    for &c in g {
        let d = match c {
            48..=57 => c - 48,
            97..=102 => c - 97 + 10,
            65..=70 => c - 65 + 10,
            _ => return None,
        };
        v = v * 16 + d;
    }
    Some(v)
}

fn parse_groups(s: &[i64]) -> Option<Vec<i64>> {
    if s.is_empty() {
        return Some(Vec::new());
    }
    s.split(|&c| c == b':' as i64).map(parse_group).collect()
}

pub fn ipv6(s: &[i64]) -> Vec<i64> {
    let colon = b':' as i64;
    let n = s.len();
    // reject ":::"
    for i in 0..n.saturating_sub(2) {
        if s[i] == colon && s[i + 1] == colon && s[i + 2] == colon {
            return vec![-1];
        }
    }
    let dc: Vec<usize> = (0..n.saturating_sub(1))
        .filter(|&i| s[i] == colon && s[i + 1] == colon)
        .collect();
    let result = match dc.len() {
        0 => {
            if n == 0 {
                None
            } else {
                match parse_groups(s) {
                    Some(g) if g.len() == 8 => Some(g),
                    _ => None,
                }
            }
        }
        1 => {
            let i = dc[0];
            match (parse_groups(&s[..i]), parse_groups(&s[i + 2..])) {
                (Some(l), Some(r)) if l.len() + r.len() <= 7 => {
                    let mut out = l.clone();
                    out.resize(8 - r.len(), 0);
                    out.extend(r);
                    Some(out)
                }
                _ => None,
            }
        }
        _ => None,
    };
    result.unwrap_or_else(|| vec![-1])
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> {
        s.bytes().map(|c| c as i64).collect()
    }
    const BAD: [i64; 1] = [-1];
    #[test]
    fn t() {
        assert_eq!(ipv6(&v("::")), vec![0; 8]);
        assert_eq!(ipv6(&v("::1")), vec![0, 0, 0, 0, 0, 0, 0, 1]);
        assert_eq!(ipv6(&v("1::")), vec![1, 0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(ipv6(&v("1:2:3:4:5:6:7::")), vec![1, 2, 3, 4, 5, 6, 7, 0]);
        assert_eq!(ipv6(&v("::2:3:4:5:6:7:8")), vec![0, 2, 3, 4, 5, 6, 7, 8]);
        assert_eq!(ipv6(&v("1:2:3:4:5:6:7:8")), vec![1, 2, 3, 4, 5, 6, 7, 8]);
        assert_eq!(ipv6(&v("1:2:3:4:5:6:7:8::")), BAD);
        assert_eq!(ipv6(&v("1:2:3:4::5:6:7:8")), BAD);
        assert_eq!(ipv6(&v("::1:2:3:4:5:6:7:8")), BAD);
        assert_eq!(ipv6(&v("1:2:3:4:5:6:7")), BAD);
        assert_eq!(ipv6(&v("1:2:3:4:5:6:7:8:9")), BAD);
        assert_eq!(ipv6(&v("")), BAD);
        assert_eq!(ipv6(&v(":")), BAD);
        assert_eq!(ipv6(&v(":::")), BAD);
        assert_eq!(ipv6(&v("1:::2")), BAD);
        assert_eq!(ipv6(&v("1::2::3")), BAD);
        assert_eq!(ipv6(&v(":1:2:3:4:5:6:7")), BAD);
        assert_eq!(ipv6(&v("1:2:3:4:5:6:7:")), BAD);
        assert_eq!(ipv6(&v(":1::")), BAD);
        assert_eq!(ipv6(&v("::1:")), BAD);
        assert_eq!(ipv6(&v("FFFF:abcd:0:00:000:0000:1:2")), vec![65535, 0xabcd, 0, 0, 0, 0, 1, 2]);
        assert_eq!(ipv6(&v("12345::")), BAD);
        assert_eq!(ipv6(&v("::ffff:1.2.3.4")), BAD);
        assert_eq!(ipv6(&v("fe80::1%eth0")), BAD);
        assert_eq!(ipv6(&v(" ::")), BAD);
        assert_eq!(ipv6(&v("g::")), BAD);
        assert_eq!(ipv6(&v("1::2:3")), vec![1, 0, 0, 0, 0, 0, 2, 3]);
    }
}
