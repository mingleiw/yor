use std::cmp::Ordering;

fn is_digit(c: i64) -> bool {
    (48..=57).contains(&c)
}

fn is_ident_char(c: i64) -> bool {
    is_digit(c) || (65..=90).contains(&c) || (97..=122).contains(&c) || c == 45
}

fn valid_numeric(s: &[i64]) -> bool {
    !s.is_empty() && s.iter().all(|&c| is_digit(c)) && !(s.len() > 1 && s[0] == 48)
}

// Compare two digit strings without leading zeros numerically.
fn cmp_num(a: &[i64], b: &[i64]) -> Ordering {
    a.len().cmp(&b.len()).then_with(|| a.cmp(b))
}

struct Ver<'a> {
    core: Vec<&'a [i64]>,
    pre: Option<Vec<&'a [i64]>>,
}

fn split_dots(s: &[i64]) -> Vec<&[i64]> {
    s.split(|&c| c == 46).collect()
}

fn parse(s: &[i64]) -> Option<Ver<'_>> {
    let (main, build) = match s.iter().position(|&c| c == 43) {
        Some(i) => (&s[..i], Some(&s[i + 1..])),
        None => (s, None),
    };
    if let Some(b) = build {
        for id in split_dots(b) {
            if id.is_empty() || !id.iter().all(|&c| is_ident_char(c)) {
                return None;
            }
        }
    }
    let (core_s, pre_s) = match main.iter().position(|&c| c == 45) {
        Some(i) => (&main[..i], Some(&main[i + 1..])),
        None => (main, None),
    };
    let core = split_dots(core_s);
    if core.len() != 3 || !core.iter().all(|p| valid_numeric(p)) {
        return None;
    }
    let pre = match pre_s {
        None => None,
        Some(p) => {
            let ids = split_dots(p);
            for id in &ids {
                if id.is_empty() || !id.iter().all(|&c| is_ident_char(c)) {
                    return None;
                }
                if id.iter().all(|&c| is_digit(c)) && id.len() > 1 && id[0] == 48 {
                    return None;
                }
            }
            Some(ids)
        }
    };
    Some(Ver { core, pre })
}

fn cmp_ident(a: &[i64], b: &[i64]) -> Ordering {
    let an = a.iter().all(|&c| is_digit(c));
    let bn = b.iter().all(|&c| is_digit(c));
    match (an, bn) {
        (true, true) => cmp_num(a, b),
        (true, false) => Ordering::Less,
        (false, true) => Ordering::Greater,
        (false, false) => a.cmp(b),
    }
}

pub fn semver_compare(a: &[i64], b: &[i64]) -> i64 {
    let (va, vb) = match (parse(a), parse(b)) {
        (Some(x), Some(y)) => (x, y),
        _ => return 2,
    };
    let mut ord = Ordering::Equal;
    for i in 0..3 {
        ord = cmp_num(va.core[i], vb.core[i]);
        if ord != Ordering::Equal {
            break;
        }
    }
    if ord == Ordering::Equal {
        ord = match (&va.pre, &vb.pre) {
            (None, None) => Ordering::Equal,
            (Some(_), None) => Ordering::Less,
            (None, Some(_)) => Ordering::Greater,
            (Some(pa), Some(pb)) => {
                let mut o = Ordering::Equal;
                for (x, y) in pa.iter().zip(pb.iter()) {
                    o = cmp_ident(x, y);
                    if o != Ordering::Equal {
                        break;
                    }
                }
                if o == Ordering::Equal {
                    pa.len().cmp(&pb.len())
                } else {
                    o
                }
            }
        };
    }
    match ord {
        Ordering::Less => -1,
        Ordering::Equal => 0,
        Ordering::Greater => 1,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn s(x: &str) -> Vec<i64> {
        x.bytes().map(|b| b as i64).collect()
    }
    fn c(a: &str, b: &str) -> i64 {
        semver_compare(&s(a), &s(b))
    }
    #[test]
    fn t() {
        let order = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0", "1.0.1", "1.1.0", "2.0.0", "10.0.0", "99999999999999999999999.0.0"];
        for i in 0..order.len() {
            for j in 0..order.len() {
                let e = if i < j { -1 } else if i == j { 0 } else { 1 };
                assert_eq!(c(order[i], order[j]), e, "{} {}", order[i], order[j]);
            }
        }
        assert_eq!(c("1.0.0+build", "1.0.0"), 0);
        assert_eq!(c("1.0.0-a+b.c", "1.0.0-a"), 0);
        assert_eq!(c("1.0.0+001", "1.0.0"), 0);
        assert_eq!(c("1.0.0-alpha-beta", "1.0.0-alpha"), 1);
        assert_eq!(c("1.0.0--", "1.0.0"), -1);
        assert_eq!(c("1.0.0-0A", "1.0.0-00A"), 1); // ASCII: "0A" > "00A"
        for bad in ["", "1", "1.0", "1.0.0.0", "01.0.0", "1.00.0", "1.0.0-", "1.0.0+", "1.0.0-01", "1.0.0-a..b", "1.0.0+a..b", "1.0.0-a_b", "1.0.0+a+b", "a.b.c", "1.0.0 ", " 1.0.0", "1..0", "-1.0.0", "1.0.0-a.", "1.0.0+a.", "1.0.0-+a", "1.0.-0"] {
            assert_eq!(c(bad, "1.0.0"), 2, "{}", bad);
            assert_eq!(c("1.0.0", bad), 2, "{}", bad);
        }
        assert_eq!(c("1.0.0+a-b", "1.0.0"), 0);
        assert_eq!(c("1.0.0-a+b-c", "1.0.0-a"), 0);
        assert_eq!(c("1.0.0-0", "1.0.0-00a"), -1);
        assert_eq!(c("0.0.0", "0.0.0"), 0);
    }
}
