pub fn utf8_count(b: &[i64]) -> i64 {
    let n = b.len();
    let mut i = 0usize;
    let mut count: i64 = 0;
    while i < n {
        let b0 = b[i];
        if !(0..=255).contains(&b0) {
            return -1;
        }
        let (len, init, min) = if b0 < 0x80 {
            (1usize, b0, 0i64)
        } else if b0 & 0xE0 == 0xC0 {
            (2, b0 & 0x1F, 0x80)
        } else if b0 & 0xF0 == 0xE0 {
            (3, b0 & 0x0F, 0x800)
        } else if b0 & 0xF8 == 0xF0 {
            (4, b0 & 0x07, 0x10000)
        } else {
            return -1;
        };
        if n - i < len {
            return -1;
        }
        let mut cp = init;
        for k in 1..len {
            let c = b[i + k];
            if !(0..=255).contains(&c) || c & 0xC0 != 0x80 {
                return -1;
            }
            cp = (cp << 6) | (c & 0x3F);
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
        assert_eq!(utf8_count(&v(b"abc")), 3);
        assert_eq!(utf8_count(&v("héllo€😀".as_bytes())), 7);
        assert_eq!(utf8_count(&[0xC0, 0x80]), -1);
        assert_eq!(utf8_count(&[0xE0, 0x80, 0x80]), -1);
        assert_eq!(utf8_count(&[0xED, 0xA0, 0x80]), -1);
        assert_eq!(utf8_count(&[0xF4, 0x90, 0x80, 0x80]), -1);
        assert_eq!(utf8_count(&[0xF4, 0x8F, 0xBF, 0xBF]), 1);
        assert_eq!(utf8_count(&[0xE2, 0x82]), -1);
        assert_eq!(utf8_count(&[0x80]), -1);
        assert_eq!(utf8_count(&[0xF8, 0x80, 0x80, 0x80, 0x80]), -1);
        assert_eq!(utf8_count(&[0xFF]), -1);
        // exhaustive-ish vs std for random 1-4 byte sequences
        let mut seed: u64 = 12345;
        for _ in 0..2_000_000 {
            seed = seed.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
            let len = (seed >> 60) as usize % 7;
            let mut bytes = Vec::new();
            let mut s2 = seed;
            for _ in 0..len {
                s2 = s2.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
                let r = (s2 >> 33) as u8;
                // bias toward interesting bytes
                let byte = match (s2 >> 20) % 4 { 0 => 0x80 | (r & 0x3F), 1 => 0xC0 | (r & 0x3F), _ => r };
                bytes.push(byte);
            }
            let exp = match std::str::from_utf8(&bytes) { Ok(s) => s.chars().count() as i64, Err(_) => -1 };
            assert_eq!(utf8_count(&v(&bytes)), exp, "{:x?}", bytes);
        }
    }
}
