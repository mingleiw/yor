
pub fn has_code(codes: &[i64], attempt: i64) -> bool {
    codes.iter().any(|&c| c == attempt)
}

fn is_digit(c: i64) -> bool {
    (48..=57).contains(&c)
}

pub fn parse_code(text: &[i64]) -> i64 {
    let digits: Vec<i64> = match text.len() {
        6 => {
            if text.iter().all(|&c| is_digit(c)) {
                text.to_vec()
            } else {
                return -1;
            }
        }
        7 => {
            let sep = text[3];
            if sep != 32 && sep != 45 {
                return -1;
            }
            let d: Vec<i64> = text[..3].iter().chain(text[4..].iter()).copied().collect();
            if d.iter().all(|&c| is_digit(c)) {
                d
            } else {
                return -1;
            }
        }
        _ => return -1,
    };
    digits.iter().fold(0i64, |acc, &c| acc * 10 + (c - 48))
}

pub fn redeem(codes: &[i64], text: &[i64]) -> Vec<i64> {
    let mut out = codes.to_vec();
    let v = parse_code(text);
    // A failed parse (-1) must never match a used code (-1).
    if v < 0 {
        return out;
    }
    if let Some(i) = out.iter().position(|&c| c == v) {
        out[i] = -1;
    }
    out
}
