fn parse(s: &[i64]) -> Option<Vec<Vec<u8>>> {
    if s.is_empty() {
        return None;
    }
    let mut fields: Vec<Vec<u8>> = Vec::new();
    let mut cur: Vec<u8> = Vec::new();
    for &c in s {
        if c == b'.' as i64 {
            if cur.is_empty() {
                return None;
            }
            fields.push(std::mem::take(&mut cur));
        } else if c >= b'0' as i64 && c <= b'9' as i64 {
            cur.push(c as u8);
        } else {
            return None;
        }
    }
    if cur.is_empty() {
        return None;
    }
    fields.push(cur);
    // strip leading zeros
    for f in fields.iter_mut() {
        let first_nz = f.iter().position(|&b| b != b'0').unwrap_or(f.len());
        f.drain(..first_nz);
    }
    Some(fields)
}

fn cmp_field(a: &[u8], b: &[u8]) -> std::cmp::Ordering {
    a.len().cmp(&b.len()).then_with(|| a.cmp(b))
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
        match cmp_field(x, y) {
            std::cmp::Ordering::Less => return -1,
            std::cmp::Ordering::Greater => return 1,
            std::cmp::Ordering::Equal => {}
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
        assert_eq!(c("1.10", "1.2"), 1);
        assert_eq!(c("1.2.1", "1.2"), 1);
        assert_eq!(c("1.2", "1.2.0.1"), -1);
        assert_eq!(c("", "1"), 2);
        assert_eq!(c("1", ""), 2);
        assert_eq!(c("1..2", "1"), 2);
        assert_eq!(c("1.", "1"), 2);
        assert_eq!(c(".1", "1"), 2);
        assert_eq!(c("1a", "1"), 2);
        assert_eq!(c("1", "1 "), 2);
        assert_eq!(c("0", "0.0.000"), 0);
        assert_eq!(c("0000000000000000000000000000000000000001", "1"), 0);
        assert_eq!(c("9999999999999999999999999999999999999999", "10000000000000000000000000000000000000000"), -1);
        assert_eq!(c("99999999999999999999999999999999999999998", "99999999999999999999999999999999999999999"), -1);
        assert_eq!(version_compare(&[0], &v("1")), 2);
        assert_eq!(c(".", "."), 2);
    }
}
