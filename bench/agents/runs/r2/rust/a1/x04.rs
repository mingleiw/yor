pub fn ipv4(s: &[i64]) -> i64 {
    let mut parts: Vec<&[i64]> = Vec::new();
    let mut start = 0usize;
    for i in 0..=s.len() {
        if i == s.len() || s[i] == 46 {
            parts.push(&s[start..i]);
            start = i + 1;
        }
    }
    if parts.len() != 4 {
        return -1;
    }
    let mut val: i64 = 0;
    for p in parts {
        if p.is_empty() || p.len() > 3 {
            return -1;
        }
        if !p.iter().all(|&c| (48..=57).contains(&c)) {
            return -1;
        }
        if p.len() > 1 && p[0] == 48 {
            return -1;
        }
        let x = p.iter().fold(0i64, |a, &c| a * 10 + (c - 48));
        if x > 255 {
            return -1;
        }
        val = val * 256 + x;
    }
    val
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> { s.bytes().map(|x| x as i64).collect() }
    #[test]
    fn t() {
        assert_eq!(ipv4(&v("0.0.0.0")), 0);
        assert_eq!(ipv4(&v("255.255.255.255")), 4294967295);
        assert_eq!(ipv4(&v("1.2.3.4")), 16909060);
        assert_eq!(ipv4(&v("01.2.3.4")), -1);
        assert_eq!(ipv4(&v("00.2.3.4")), -1);
        assert_eq!(ipv4(&v("256.2.3.4")), -1);
        assert_eq!(ipv4(&v("1.2.3")), -1);
        assert_eq!(ipv4(&v("1.2.3.4.")), -1);
        assert_eq!(ipv4(&v(".1.2.3")), -1);
        assert_eq!(ipv4(&v("1..2.3")), -1);
        assert_eq!(ipv4(&v("1.2.3. 4")), -1);
        assert_eq!(ipv4(&v("1.2.3.+4")), -1);
        assert_eq!(ipv4(&v("1.2.3.1000")), -1);
        assert_eq!(ipv4(&v("")), -1);
        assert_eq!(ipv4(&v("...")), -1);
    }
}
