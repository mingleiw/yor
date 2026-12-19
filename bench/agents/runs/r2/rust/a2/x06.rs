pub fn isqrt(n: i64) -> i64 {
    if n <= 0 {
        return 0;
    }
    let nn = n as i128;
    let mut r = (n as f64).sqrt() as i128;
    if r < 0 {
        r = 0;
    }
    while r * r > nn {
        r -= 1;
    }
    while (r + 1) * (r + 1) <= nn {
        r += 1;
    }
    r as i64
}
