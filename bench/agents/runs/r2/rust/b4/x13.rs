pub fn rle_decode(s: &[i64]) -> Vec<i64> {
    let is_digit = |c: i64| (48..=57).contains(&c);
    let mut out: Vec<i64> = Vec::new();
    let n = s.len();
    let mut i = 0usize;
    while i < n {
        // count
        if !is_digit(s[i]) || s[i] == 48 {
            return vec![-1];
        }
        let mut count: i64 = 0;
        let mut digits = 0usize;
        while i < n && is_digit(s[i]) {
            digits += 1;
            if digits > 3 {
                return vec![-1];
            }
            count = count * 10 + (s[i] - 48);
            i += 1;
        }
        if i >= n {
            return vec![-1];
        }
        let c = s[i];
        if !(33..=126).contains(&c) || is_digit(c) {
            return vec![-1];
        }
        i += 1;
        for _ in 0..count {
            out.push(c);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn e(s: &str) -> Vec<i64> { s.bytes().map(|b| b as i64).collect() }
    #[test]
    fn t() {
        assert_eq!(rle_decode(&[]), Vec::<i64>::new());
        assert_eq!(rle_decode(&e("3a2b")), e("aaabb"));
        assert_eq!(rle_decode(&e("0a")), vec![-1]);
        assert_eq!(rle_decode(&e("05a")), vec![-1]);
        assert_eq!(rle_decode(&e("1000a")), vec![-1]);
        assert_eq!(rle_decode(&e("999a")).len(), 999);
        assert_eq!(rle_decode(&e("3")), vec![-1]);
        assert_eq!(rle_decode(&e("a")), vec![-1]);
        assert_eq!(rle_decode(&e("3a b")), vec![-1]);
        assert_eq!(rle_decode(&e("3 ")), vec![-1]);
        assert_eq!(rle_decode(&e("1~1!")), e("~!"));
        assert_eq!(rle_decode(&[49, 127]), vec![-1]);
        assert_eq!(rle_decode(&[49, 0]), vec![-1]);
        assert_eq!(rle_decode(&e("10a")), e("aaaaaaaaaa"));
    }
}
