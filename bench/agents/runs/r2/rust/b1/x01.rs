pub fn utf8_count(b: &[i64]) -> i64 {
    let n = b.len();
    let mut i = 0usize;
    let mut count: i64 = 0;
    // Validate all values are bytes.
    if b.iter().any(|&x| x < 0 || x > 255) {
        return -1;
    }
    while i < n {
        let c = b[i] as u32;
        let (len, init, min) = if c < 0x80 {
            (1usize, c, 0u32)
        } else if c & 0xE0 == 0xC0 {
            (2, c & 0x1F, 0x80)
        } else if c & 0xF0 == 0xE0 {
            (3, c & 0x0F, 0x800)
        } else if c & 0xF8 == 0xF0 {
            (4, c & 0x07, 0x10000)
        } else {
            return -1;
        };
        if i + len > n {
            return -1;
        }
        let mut cp = init;
        for k in 1..len {
            let cc = b[i + k] as u32;
            if cc & 0xC0 != 0x80 {
                return -1;
            }
            cp = (cp << 6) | (cc & 0x3F);
        }
        if cp < min || cp > 0x10FFFF || (0xD800..=0xDFFF).contains(&cp) {
            return -1;
        }
        count += 1;
        i += len;
    }
    count
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &[u8]) -> Vec<i64> { s.iter().map(|&x| x as i64).collect() }
    #[test]
    fn t() {
        assert_eq!(utf8_count(&[]), 0);
        assert_eq!(utf8_count(&v("héllo€😀".as_bytes())), 7);
        assert_eq!(utf8_count(&v(&[0xC0, 0x80])), -1);
        assert_eq!(utf8_count(&v(&[0xE0, 0x9F, 0xBF])), -1);
        assert_eq!(utf8_count(&v(&[0xED, 0xA0, 0x80])), -1);
        assert_eq!(utf8_count(&v(&[0xF4, 0x90, 0x80, 0x80])), -1);
        assert_eq!(utf8_count(&v(&[0xF4, 0x8F, 0xBF, 0xBF])), 1);
        assert_eq!(utf8_count(&v(&[0xF0, 0x8F, 0xBF, 0xBF])), -1);
        assert_eq!(utf8_count(&v(&[0xE2, 0x82])), -1);
        assert_eq!(utf8_count(&v(&[0x80])), -1);
        assert_eq!(utf8_count(&v(&[0xF8, 0x88, 0x80, 0x80, 0x80])), -1);
        assert_eq!(utf8_count(&v(&[0xFF])), -1);
        // exhaustive-ish check vs std on all 1..3 byte sequences
        for a in 0..256u32 { for b2 in 0..256u32 {
            let s = [a as u8, b2 as u8];
            let e = match std::str::from_utf8(&s) { Ok(x) => x.chars().count() as i64, Err(_) => -1 };
            assert_eq!(utf8_count(&v(&s)), e, "{:?}", s);
            for c in [0x80u8, 0xBF, 0x41, 0x9F, 0xA0, 0x8F, 0x90] {
                let s = [a as u8, b2 as u8, c];
                let e = match std::str::from_utf8(&s) { Ok(x) => x.chars().count() as i64, Err(_) => -1 };
                assert_eq!(utf8_count(&v(&s)), e, "{:?}", s);
                for d in [0x80u8, 0xBF, 0x41] {
                    let s = [a as u8, b2 as u8, c, d];
                    let e = match std::str::from_utf8(&s) { Ok(x) => x.chars().count() as i64, Err(_) => -1 };
                    assert_eq!(utf8_count(&v(&s)), e, "{:?}", s);
                }
            }
        }}
    }
}
