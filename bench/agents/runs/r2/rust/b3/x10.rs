fn parse(s: &[i64]) -> Option<Vec<Vec<u8>>> {
    if s.is_empty() {
        return None;
    }
    let mut fields: Vec<Vec<u8>> = vec![Vec::new()];
    for &c in s {
        if c == b'.' as i64 {
            fields.push(Vec::new());
        } else if c >= b'0' as i64 && c <= b'9' as i64 {
            fields.last_mut().unwrap().push(c as u8);
        } else {
            return None;
        }
    }
    if fields.iter().any(|f| f.is_empty()) {
        return None;
    }
    // strip leading zeros
    Some(
        fields
            .into_iter()
            .map(|f| {
                let start = f.iter().position(|&c| c != b'0').unwrap_or(f.len());
                f[start..].to_vec()
            })
            .collect(),
    )
}

pub fn version_compare(a: &[i64], b: &[i64]) -> i64 {
    let (fa, fb) = match (parse(a), parse(b)) {
        (Some(x), Some(y)) => (x, y),
        _ => return 2,
    };
    let n = fa.len().max(fb.len());
    let empty: Vec<u8> = Vec::new();
    for i in 0..n {
        let x = fa.get(i).unwrap_or(&empty);
        let y = fb.get(i).unwrap_or(&empty);
        let ord = x.len().cmp(&y.len()).then_with(|| x.cmp(y));
        match ord {
            std::cmp::Ordering::Less => return -1,
            std::cmp::Ordering::Greater => return 1,
            _ => {}
        }
    }
    0
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }
    fn c(a: &str, b: &str) -> i64 {
        version_compare(&v(a), &v(b))
    }
    #[test]
    fn t() {
        assert_eq!(c("1.2", "1.2.0.0"), 0);
        assert_eq!(c("1.01", "1.1"), 0);
        assert_eq!(c("1.2", "1.10"), -1);
        assert_eq!(c("1.10", "1.9"), 1);
        assert_eq!(c("", "1"), 2);
        assert_eq!(c("1..2", "1"), 2);
        assert_eq!(c("1.", "1"), 2);
        assert_eq!(c(".1", "1"), 2);
        assert_eq!(c("1", "a"), 2);
        assert_eq!(c("1.0.1", "1"), 1);
        assert_eq!(c("0", "0.0.0"), 0);
        assert_eq!(c("00000000000000000000000000000000000000001", "1"), 0);
        assert_eq!(c("9999999999999999999999999999999999999999", "10000000000000000000000000000000000000000"), -1);
        assert_eq!(version_compare(&[49, 0], &v("1")), 2);
    }
}
