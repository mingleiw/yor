pub fn reserve(avail: &[i64], start: i64, length: i64, desks: i64) -> Vec<i64> {
    let mut out = avail.to_vec();
    if start < 0 || length < 1 {
        return out;
    }
    let n = out.len() as i128;
    let s = start as i128;
    let e = (s + length as i128).min(n);
    let mut k = s;
    while k < e {
        let i = k as usize;
        out[i] = out[i].wrapping_sub(desks);
        k += 1;
    }
    out
}

pub fn fits(avail: &[i64], length: i64, desks: i64) -> Vec<i64> {
    let mut res = Vec::new();
    let n = avail.len();
    if length < 1 || (length as u64) > n as u64 {
        return res;
    }
    let len = length as usize;
    // run = number of consecutive slots ending at index i with >= desks free
    let mut run: usize = 0;
    for i in 0..n {
        if avail[i] >= desks {
            run += 1;
        } else {
            run = 0;
        }
        if run >= len {
            res.push((i + 1 - len) as i64);
        }
    }
    res
}

pub fn parse_time(text: &[i64]) -> i64 {
    let is_digit = |c: i64| (48..=57).contains(&c);
    let n = text.len();
    if n != 4 && n != 5 {
        return -1;
    }
    let hlen = n - 3;
    if text[hlen] != 58 {
        return -1;
    }
    for &c in &text[..hlen] {
        if !is_digit(c) {
            return -1;
        }
    }
    if !is_digit(text[hlen + 1]) || !is_digit(text[hlen + 2]) {
        return -1;
    }
    let mut hour = 0i64;
    for &c in &text[..hlen] {
        hour = hour * 10 + (c - 48);
    }
    let minutes = (text[hlen + 1] - 48) * 10 + (text[hlen + 2] - 48);
    if hour > 23 || minutes > 59 || minutes % 15 != 0 {
        return -1;
    }
    4 * hour + minutes / 15
}
