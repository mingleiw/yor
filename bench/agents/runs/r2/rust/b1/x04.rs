pub fn ipv4(s: &[i64]) -> i64 {
    let mut parts: Vec<&[i64]> = Vec::new();
    for p in s.split(|&c| c == b'.' as i64) {
        parts.push(p);
    }
    if parts.len() != 4 {
        return -1;
    }
    let mut result: i64 = 0;
    for p in parts {
        if p.is_empty() || p.len() > 3 {
            return -1;
        }
        if !p.iter().all(|&c| (b'0' as i64..=b'9' as i64).contains(&c)) {
            return -1;
        }
        if p.len() > 1 && p[0] == b'0' as i64 {
            return -1;
        }
        let v = p.iter().fold(0i64, |acc, &c| acc * 10 + (c - b'0' as i64));
        if v > 255 {
            return -1;
        }
        result = result * 256 + v;
    }
    result
}

#[cfg(test)]
mod tests {
    use super::*;
    fn f(s: &str) -> i64 { ipv4(&s.bytes().map(|x| x as i64).collect::<Vec<_>>()) }
    #[test]
    fn t() {
        assert_eq!(f("0.0.0.0"), 0);
        assert_eq!(f("255.255.255.255"), 4294967295);
        assert_eq!(f("192.168.1.1"), 3232235777);
        assert_eq!(f("1.2.3.4"), 16909060);
        for bad in ["", "1.2.3", "1.2.3.4.5", "1..2.3", ".1.2.3", "1.2.3.", "256.1.1.1", "01.1.1.1", "00.1.1.1", "1.2.3.4 ", " 1.2.3.4", "+1.2.3.4", "-1.2.3.4", "1.2.3.0004", "1.2.3.a", "1000.1.1.1", "...", "1.2.3.4."] {
            assert_eq!(f(bad), -1, "{}", bad);
        }
        assert_eq!(f("10.0.100.200"), 167797960);
    }
}
