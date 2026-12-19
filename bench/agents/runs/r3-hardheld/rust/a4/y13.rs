pub fn rle_encode(s: &[i64]) -> Vec<i64> {
    for &c in s {
        if !(33..=126).contains(&c) || (48..=57).contains(&c) {
            return vec![-1];
        }
    }
    let mut out = Vec::new();
    let mut i = 0usize;
    while i < s.len() {
        let mut j = i;
        while j < s.len() && s[j] == s[i] {
            j += 1;
        }
        let len = j - i;
        if len > 1 {
            for b in len.to_string().bytes() {
                out.push(b as i64);
            }
        }
        out.push(s[i]);
        i = j;
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn enc(s: &str) -> String {
        let v: Vec<i64> = s.bytes().map(|b| b as i64).collect();
        rle_encode(&v).iter().map(|&c| c as u8 as char).collect()
    }
    #[test]
    fn t() {
        assert_eq!(enc("aaabccdddd"), "3ab2c4d");
        assert_eq!(enc(""), "");
        assert_eq!(enc("a"), "a");
        assert_eq!(enc(&"z".repeat(400)), "400z");
        assert_eq!(enc(&"!".repeat(10)), "10!");
        assert_eq!(enc("~~!"), "2~!");
        assert_eq!(rle_encode(&[97, 48]), vec![-1]);
        assert_eq!(rle_encode(&[32]), vec![-1]);
        assert_eq!(rle_encode(&[127]), vec![-1]);
        assert_eq!(rle_encode(&[57]), vec![-1]);
        assert_eq!(rle_encode(&[0]), vec![-1]);
        assert_eq!(rle_encode(&[33, 126, 47, 58]), vec![33, 126, 47, 58]);
    }
}
