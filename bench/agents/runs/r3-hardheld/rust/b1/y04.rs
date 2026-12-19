fn hex_val(c: i64) -> Option<i64> {
    match c {
        48..=57 => Some(c - 48),
        97..=102 => Some(c - 97 + 10),
        65..=70 => Some(c - 65 + 10),
        _ => None,
    }
}

// Parse colon-separated groups; empty slice -> zero groups.
fn parse_groups(s: &[i64]) -> Option<Vec<i64>> {
    let mut out = Vec::new();
    if s.is_empty() {
        return Some(out);
    }
    for g in s.split(|&c| c == 58) {
        if g.is_empty() || g.len() > 4 {
            return None;
        }
        let mut v = 0i64;
        for &c in g {
            v = v * 16 + hex_val(c)?;
        }
        out.push(v);
    }
    Some(out)
}

fn find_dc(s: &[i64], from: usize) -> Option<usize> {
    if s.len() < 2 {
        return None;
    }
    (from..s.len() - 1).find(|&i| s[i] == 58 && s[i + 1] == 58)
}

fn parse(s: &[i64]) -> Option<Vec<i64>> {
    if s.is_empty() {
        return None;
    }
    match find_dc(s, 0) {
        Some(i) => {
            if find_dc(s, i + 1).is_some() {
                return None;
            }
            let left = parse_groups(&s[..i])?;
            let right = parse_groups(&s[i + 2..])?;
            if left.len() + right.len() > 7 {
                return None;
            }
            let mut out = left;
            let zeros = 8 - out.len() - right.len();
            out.extend(std::iter::repeat(0).take(zeros));
            out.extend(right);
            Some(out)
        }
        None => {
            let g = parse_groups(s)?;
            if g.len() != 8 {
                return None;
            }
            Some(g)
        }
    }
}

pub fn ipv6(s: &[i64]) -> Vec<i64> {
    parse(s).unwrap_or_else(|| vec![-1])
}
