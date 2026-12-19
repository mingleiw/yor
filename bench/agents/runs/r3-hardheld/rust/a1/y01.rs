pub fn utf16_count(u: &[i64]) -> i64 {
    let mut i = 0usize;
    let mut count: i64 = 0;
    while i < u.len() {
        let c = u[i];
        if (0xD800..=0xDBFF).contains(&c) {
            if i + 1 < u.len() && (0xDC00..=0xDFFF).contains(&u[i + 1]) {
                count += 1;
                i += 2;
            } else {
                return -1;
            }
        } else if (0xDC00..=0xDFFF).contains(&c) {
            return -1;
        } else {
            count += 1;
            i += 1;
        }
    }
    count
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(utf16_count(&[]), 0);
        assert_eq!(utf16_count(&[65, 66]), 2);
        assert_eq!(utf16_count(&[0xD800, 0xDC00]), 1);
        assert_eq!(utf16_count(&[0xD800]), -1);
        assert_eq!(utf16_count(&[0xDC00]), -1);
        assert_eq!(utf16_count(&[0xD800, 0xD800, 0xDC00]), -1);
        assert_eq!(utf16_count(&[0xDBFF, 0xDFFF, 0xFFFF, 0, 0xD7FF, 0xE000]), 5);
        assert_eq!(utf16_count(&[65, 0xD800, 66]), -1);
    }
}
