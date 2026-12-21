const SLASH: i64 = 47;
const DOT: i64 = 46;

/// Canonical form of an upload path. Panics on an empty path or on any
/// character outside 33..=126. Runs in O(len(path)).
pub fn normalize_path(path: &[i64]) -> Vec<i64> {
    if path.is_empty() {
        panic!("normalize_path: empty path");
    }
    if path.iter().any(|&c| !(33..=126).contains(&c)) {
        panic!("normalize_path: path holds a character outside 33..126");
    }

    // Kept parts as (start, end) ranges into `path`; `..` pops in O(1).
    let mut kept: Vec<(usize, usize)> = Vec::new();
    let mut start = 0;
    for i in 0..=path.len() {
        if i < path.len() && path[i] != SLASH {
            continue;
        }
        let part = &path[start..i];
        if part == [DOT, DOT] {
            kept.pop();
        } else if !part.is_empty() && part != [DOT] {
            kept.push((start, i));
        }
        start = i + 1;
    }

    let mut out = Vec::with_capacity(path.len() + 1);
    for &(s, e) in &kept {
        out.push(SLASH);
        out.extend_from_slice(&path[s..e]);
    }
    if out.is_empty() {
        out.push(SLASH);
    }
    out
}

/// True if `link` is `/s/<key>` or `/s/<key>/...`. Panics (without revealing
/// the key) on an empty key or one holding a non-alphanumeric character.
/// The comparison does not stop at the first mismatch and never branches on
/// a key character.
pub fn link_ok(key: &[i64], link: &[i64]) -> bool {
    check_key(key);

    if link.len() < 3 || link[0] != SLASH || link[1] != 115 || link[2] != SLASH {
        return false;
    }
    let rest = &link[3..];
    let token_len = rest.iter().position(|&c| c == SLASH).unwrap_or(rest.len());
    let token = &rest[..token_len];

    // Accumulate every difference; length mismatch counts as a difference.
    let mut diff: i64 = (token_len ^ key.len()) as i64;
    for (i, &k) in key.iter().enumerate() {
        let t = if i < token_len { token[i] } else { -1 };
        diff |= k ^ t;
    }
    diff == 0
}

/// Panics if the key is empty or not made only of ASCII letters and digits.
/// The check is branch-free over the key's characters and never prints them.
fn check_key(key: &[i64]) {
    let mut ok = !key.is_empty();
    for &c in key {
        let digit = (c >= 48) & (c <= 57);
        let upper = (c >= 65) & (c <= 90);
        let lower = (c >= 97) & (c <= 122);
        ok &= digit | upper | lower;
    }
    if !ok {
        panic!("link_ok: invalid share key");
    }
}

/// 1/0 per file: accepted if size >= 1 and it fits in what is left of the
/// quota. Never modifies `sizes`; O(len(sizes)); no overflow.
pub fn accept_uploads(sizes: &[i64], quota: i64) -> Vec<i64> {
    let quota = quota as i128;
    let mut used: i128 = 0;
    sizes
        .iter()
        .map(|&s| {
            let s = s as i128;
            if s >= 1 && used + s <= quota {
                used += s;
                1
            } else {
                0
            }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    fn t(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn normalize_examples() {
        assert_eq!(normalize_path(&t("/a//b/./c/../d/")), t("/a/b/d"));
        assert_eq!(normalize_path(&t("/../x/..")), t("/"));
        assert_eq!(normalize_path(&t("a/b")), t("/a/b"));
        assert_eq!(normalize_path(&t("/")), t("/"));
        assert_eq!(normalize_path(&t("...")), t("/..."));
        assert_eq!(normalize_path(&t("a/..b/.c")), t("/a/..b/.c"));
        assert_eq!(normalize_path(&t("a/b/../../..")), t("/"));
    }

    #[test]
    fn normalize_long() {
        let mut p = Vec::new();
        for _ in 0..200_000 {
            p.extend(t("ab/../"));
        }
        assert_eq!(normalize_path(&p), t("/"));
    }

    #[test]
    #[should_panic]
    fn normalize_empty() {
        normalize_path(&[]);
    }

    #[test]
    #[should_panic]
    fn normalize_space() {
        normalize_path(&t("/a b"));
    }

    #[test]
    #[should_panic]
    fn normalize_non_ascii() {
        normalize_path(&[47, 200]);
    }

    #[test]
    fn link_examples() {
        let k = t("k3Y");
        assert!(link_ok(&k, &t("/s/k3Y/report.pdf")));
        assert!(link_ok(&k, &t("/s/k3Y")));
        assert!(link_ok(&k, &t("/s/k3Y/")));
        assert!(!link_ok(&k, &t("/s/k3y")));
        assert!(!link_ok(&k, &t("/s/k3Yz")));
        assert!(!link_ok(&k, &t("/s/k3")));
        assert!(!link_ok(&k, &t("/s/")));
        assert!(!link_ok(&k, &t("/x/k3Y")));
        assert!(!link_ok(&k, &[]));
        assert!(!link_ok(&k, &[47, 115, 47, i64::MIN, i64::MAX, -1]));
        assert!(!link_ok(&t("a"), &[47, 115, 47, 97 + (1 << 40)]));
    }

    #[test]
    #[should_panic]
    fn link_empty_key() {
        link_ok(&[], &t("/s/"));
    }

    #[test]
    #[should_panic]
    fn link_bad_key() {
        link_ok(&t("a-b"), &t("/s/a-b"));
    }

    #[test]
    fn uploads() {
        let sizes = vec![5, 0, 7, 3, -2];
        assert_eq!(accept_uploads(&sizes, 9), vec![1, 0, 0, 1, 0]);
        assert_eq!(sizes, vec![5, 0, 7, 3, -2]);
        assert_eq!(accept_uploads(&[1, 1], -5), vec![0, 0]);
        assert_eq!(accept_uploads(&[i64::MAX, i64::MAX, 1], i64::MAX), vec![1, 0, 0]);
        assert_eq!(accept_uploads(&[i64::MIN, 1], 1), vec![0, 1]);
        assert_eq!(accept_uploads(&[], 3), Vec::<i64>::new());
        let big = vec![1; 300_000];
        assert_eq!(accept_uploads(&big, 299_999).iter().sum::<i64>(), 299_999);
    }
}
