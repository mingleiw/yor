pub fn parse_bounded(text: &[i64]) -> i64 {
    assert!(!text.is_empty() && text.len() <= 40, "parse_bounded: length must be in 1..=40");
    for &c in text {
        assert!((32..=126).contains(&c), "parse_bounded: character code out of printable range");
    }
    let mut i = 0usize;
    let mut neg = false;
    if text[0] == 43 || text[0] == 45 {
        neg = text[0] == 45;
        i = 1;
    }
    if i >= text.len() {
        return i64::MIN;
    }
    for &c in &text[i..] {
        if !(48..=57).contains(&c) {
            return i64::MIN;
        }
    }
    const LIMIT: i128 = 1_000_000_000_000_000_000;
    let mut v: i128 = 0;
    let mut over = false;
    for &c in &text[i..] {
        v = v * 10 + (c - 48) as i128;
        if v > LIMIT {
            over = true;
            break;
        }
    }
    if over {
        return i64::MAX;
    }
    let r = if neg { -v } else { v };
    r as i64
}
