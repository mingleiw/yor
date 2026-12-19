fn b64_val(c: i64) -> Option<u32> {
    match c {
        65..=90 => Some((c - 65) as u32),
        97..=122 => Some((c - 97 + 26) as u32),
        48..=57 => Some((c - 48 + 52) as u32),
        43 => Some(62),
        47 => Some(63),
        _ => None,
    }
}

pub fn b64(s: &[i64]) -> Vec<i64> {
    let invalid = vec![-1i64];
    if s.len() % 4 != 0 {
        return invalid;
    }
    let groups = s.len() / 4;
    let mut out: Vec<i64> = Vec::new();
    for g in 0..groups {
        let chunk = &s[g * 4..g * 4 + 4];
        let last = g + 1 == groups;
        // determine padding count
        let pad = if last && chunk[2] == 61 && chunk[3] == 61 {
            2
        } else if last && chunk[3] == 61 {
            1
        } else {
            0
        };
        let mut bits: u32 = 0;
        for (i, &c) in chunk.iter().enumerate() {
            if i >= 4 - pad {
                bits <<= 6;
                continue;
            }
            match b64_val(c) {
                Some(v) => bits = (bits << 6) | v,
                None => return invalid,
            }
        }
        let b0 = ((bits >> 16) & 0xFF) as i64;
        let b1 = ((bits >> 8) & 0xFF) as i64;
        let b2 = (bits & 0xFF) as i64;
        match pad {
            0 => {
                out.push(b0);
                out.push(b1);
                out.push(b2);
            }
            1 => {
                if b2 != 0 {
                    return invalid;
                }
                out.push(b0);
                out.push(b1);
            }
            _ => {
                if b1 != 0 || b2 != 0 {
                    return invalid;
                }
                out.push(b0);
            }
        }
    }
    out
}
