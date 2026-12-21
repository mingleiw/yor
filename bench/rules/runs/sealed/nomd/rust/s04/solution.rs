
pub fn normalize_path(path: &[i64]) -> Vec<i64> {
    let mut parts: Vec<&[i64]> = Vec::new();
    for part in path.split(|&c| c == 47) {
        if part.is_empty() || part == [46] {
            continue;
        }
        if part == [46, 46] {
            parts.pop();
            continue;
        }
        parts.push(part);
    }
    let mut out = Vec::new();
    if parts.is_empty() {
        out.push(47);
        return out;
    }
    for p in parts {
        out.push(47);
        out.extend_from_slice(p);
    }
    out
}

pub fn link_ok(key: &[i64], link: &[i64]) -> bool {
    if link.len() < 3 || link[0] != 47 || link[1] != 115 || link[2] != 47 {
        return false;
    }
    let rest = &link[3..];
    let end = rest.iter().position(|&c| c == 47).unwrap_or(rest.len());
    let token = &rest[..end];
    token == key
}

pub fn accept_uploads(sizes: &[i64], quota: i64) -> Vec<i64> {
    let mut used: i128 = 0;
    let q = quota as i128;
    sizes
        .iter()
        .map(|&s| {
            let s = s as i128;
            if s >= 1 && used + s <= q {
                used += s;
                1
            } else {
                0
            }
        })
        .collect()
}
