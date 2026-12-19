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
        } else if (0..=0xFFFF).contains(&c) {
            count += 1;
            i += 1;
        } else {
            return -1;
        }
    }
    count
}
