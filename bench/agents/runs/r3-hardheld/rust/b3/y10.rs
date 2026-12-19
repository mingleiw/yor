fn is_ident_char(c: i64) -> bool {
    (c >= b'0' as i64 && c <= b'9' as i64)
        || (c >= b'A' as i64 && c <= b'Z' as i64)
        || (c >= b'a' as i64 && c <= b'z' as i64)
        || c == b'-' as i64
}

fn is_digit(c: i64) -> bool {
    c >= b'0' as i64 && c <= b'9' as i64
}

fn split_on(s: &[i64], sep: i64) -> Vec<&[i64]> {
    s.split(|&c| c == sep).collect()
}

fn valid_numeric(s: &[i64]) -> bool {
    !s.is_empty() && s.iter().all(|&c| is_digit(c)) && !(s.len() > 1 && s[0] == b'0' as i64)
}

#[derive(Clone)]
enum Ident<'a> {
    Num(&'a [i64]),
    Alpha(&'a [i64]),
}

struct Version<'a> {
    core: [&'a [i64]; 3],
    pre: Vec<Ident<'a>>,
}

fn parse(s: &[i64]) -> Option<Version<'_>> {
    // split off build metadata at first '+'
    let (main, build) = match s.iter().position(|&c| c == b'+' as i64) {
        Some(p) => (&s[..p], Some(&s[p + 1..])),
        None => (s, None),
    };
    if let Some(b) = build {
        for id in split_on(b, b'.' as i64) {
            if id.is_empty() || !id.iter().all(|&c| is_ident_char(c)) {
                return None;
            }
        }
    }
    // split off pre-release at first '-'
    let (core, pre) = match main.iter().position(|&c| c == b'-' as i64) {
        Some(p) => (&main[..p], Some(&main[p + 1..])),
        None => (main, None),
    };
    let parts = split_on(core, b'.' as i64);
    if parts.len() != 3 {
        return None;
    }
    for p in &parts {
        if !valid_numeric(p) {
            return None;
        }
    }
    let mut pre_ids = Vec::new();
    if let Some(pr) = pre {
        for id in split_on(pr, b'.' as i64) {
            if id.is_empty() || !id.iter().all(|&c| is_ident_char(c)) {
                return None;
            }
            if id.iter().all(|&c| is_digit(c)) {
                if id.len() > 1 && id[0] == b'0' as i64 {
                    return None;
                }
                pre_ids.push(Ident::Num(id));
            } else {
                pre_ids.push(Ident::Alpha(id));
            }
        }
    }
    Some(Version {
        core: [parts[0], parts[1], parts[2]],
        pre: pre_ids,
    })
}

// Compare digit strings without leading zeros numerically.
fn cmp_num(a: &[i64], b: &[i64]) -> std::cmp::Ordering {
    a.len().cmp(&b.len()).then_with(|| a.cmp(b))
}

pub fn semver_compare(a: &[i64], b: &[i64]) -> i64 {
    use std::cmp::Ordering;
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
        ord = match (va.pre.is_empty(), vb.pre.is_empty()) {
            (true, true) => Ordering::Equal,
            (true, false) => Ordering::Greater,
            (false, true) => Ordering::Less,
            (false, false) => {
                let mut o = Ordering::Equal;
                for (x, y) in va.pre.iter().zip(vb.pre.iter()) {
                    o = match (x, y) {
                        (Ident::Num(p), Ident::Num(q)) => cmp_num(p, q),
                        (Ident::Num(_), Ident::Alpha(_)) => Ordering::Less,
                        (Ident::Alpha(_), Ident::Num(_)) => Ordering::Greater,
                        (Ident::Alpha(p), Ident::Alpha(q)) => p.cmp(q),
                    };
                    if o != Ordering::Equal {
                        break;
                    }
                }
                if o == Ordering::Equal {
                    o = va.pre.len().cmp(&vb.pre.len());
                }
                o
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
    fn c(a: &str, b: &str) -> i64 {
        let x: Vec<i64> = a.bytes().map(|c| c as i64).collect();
        let y: Vec<i64> = b.bytes().map(|c| c as i64).collect();
        semver_compare(&x, &y)
    }
    #[test]
    fn t() {
        let order = ["1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta",
            "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0", "1.0.1", "1.1.0", "2.0.0", "10.0.0",
            "99999999999999999999999.0.0"];
        for i in 0..order.len() {
            for j in 0..order.len() {
                let e = if i < j { -1 } else if i == j { 0 } else { 1 };
                assert_eq!(c(order[i], order[j]), e, "{} {}", order[i], order[j]);
            }
        }
        assert_eq!(c("1.0.0+abc", "1.0.0+def"), 0);
        assert_eq!(c("1.0.0-a+001", "1.0.0-a"), 0);
        assert_eq!(c("1.0.0-a-b--", "1.0.0-a"), 1);
        assert_eq!(c("1.0.0--", "1.0.0"), -1);
        assert_eq!(c("1.0.0-0A", "1.0.0-01"), 2);
        assert_eq!(c("1.0.0-0A", "1.0.0-1"), 1);
        assert_eq!(c("1.0.0-00A", "1.0.0"), -1);
        for bad in ["", "1", "1.0", "1.0.0.0", "01.0.0", "1.00.0", "1.0.0-", "1.0.0+", "1.0.0-a..b",
            "1.0.0-01", "1.0.0+a+b", "1.0.0-a_b", "a.b.c", "1.0.0 ", "1..0", "1.0.0-+a", "1.0.0+a.", "-1.0.0",
            "1.0.0-a.", "1.0.0+.a", "+1.0.0", "1.0.0-é"] {
            assert_eq!(c(bad, "1.0.0"), 2, "{}", bad);
            assert_eq!(c("1.0.0", bad), 2, "{}", bad);
        }
        assert_eq!(c("1.0.0+0001.-", "1.0.0"), 0);
        assert_eq!(c("0.0.0", "0.0.0"), 0);
        assert_eq!(c("1.2.3-a.10", "1.2.3-a.9"), 1);
        assert_eq!(c("1.2.3-B", "1.2.3-a"), -1);
    }
}
