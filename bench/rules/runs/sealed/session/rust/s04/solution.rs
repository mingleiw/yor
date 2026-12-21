const SLASH: i64 = 47;
const DOT: i64 = 46;
const QUESTION: i64 = 63;

/// Canonical form of an upload path. Panics on an empty path or on any
/// character outside 33..126 (the whole input is checked, query string included).
/// Everything from the first `?` on is dropped before normalizing.
pub fn normalize_path(path: &[i64]) -> Vec<i64> {
    if path.is_empty() {
        panic!("normalize_path: empty path");
    }
    if path.iter().any(|&c| !(33..=126).contains(&c)) {
        panic!("normalize_path: path holds a character outside printable ASCII 33..126");
    }
    let end = path.iter().position(|&c| c == QUESTION).unwrap_or(path.len());
    let path = &path[..end];

    // Kept parts as (start, end) ranges into `path`; O(len(path)) overall.
    let mut kept: Vec<(usize, usize)> = Vec::new();
    for part in split_ranges(path) {
        let seg = &path[part.0..part.1];
        if seg.is_empty() || seg == [DOT] {
            continue;
        }
        if seg == [DOT, DOT] {
            kept.pop();
            continue;
        }
        kept.push(part);
    }

    let mut out = Vec::with_capacity(path.len() + 1);
    if kept.is_empty() {
        out.push(SLASH);
    }
    for (s, e) in kept {
        out.push(SLASH);
        out.extend_from_slice(&path[s..e]);
    }
    out
}

/// Ranges of the parts of `path` between `/` separators.
fn split_ranges(path: &[i64]) -> Vec<(usize, usize)> {
    let mut parts = Vec::new();
    let mut start = 0;
    for (i, &c) in path.iter().enumerate() {
        if c == SLASH {
            parts.push((start, i));
            start = i + 1;
        }
    }
    parts.push((start, path.len()));
    parts
}

/// 1 if `c` is an ASCII letter or digit, else 0, computed without branching on `c`.
fn is_alnum_bit(c: i64) -> i64 {
    let digit = ((c.wrapping_sub(48) as u64) < 10) as i64;
    let upper = ((c.wrapping_sub(65) as u64) < 26) as i64;
    let lower = ((c.wrapping_sub(97) as u64) < 26) as i64;
    digit | upper | lower
}

/// Maps A-Z to a-z and leaves every other value unchanged, without branching on `c`.
fn fold_case(c: i64) -> i64 {
    let upper = ((c.wrapping_sub(65) as u64) < 26) as i64;
    c | (upper << 5)
}

/// True if `link` is `/s/<token>` or `/s/<token>/...` and the token equals `key`
/// ignoring ASCII case. Panics (without revealing the key) on an empty key or a
/// key with a character that is not an ASCII letter or digit. The comparison
/// always walks the whole key, so its time does not depend on where the first
/// difference is.
pub fn link_ok(key: &[i64], link: &[i64]) -> bool {
    let mut bad: i64 = (key.is_empty()) as i64;
    for &k in key {
        bad |= 1 ^ is_alnum_bit(k);
    }
    if bad != 0 {
        panic!("link_ok: invalid share key");
    }

    if link.len() < 3 || link[0] != SLASH || link[1] != 115 || link[2] != SLASH {
        return false;
    }
    let rest = &link[3..];
    let token_len = rest.iter().position(|&c| c == SLASH).unwrap_or(rest.len());
    let token = &rest[..token_len];

    let mut diff: u64 = (token_len != key.len()) as u64;
    for (i, &k) in key.iter().enumerate() {
        // Past the token's end, compare against 0, which never equals a key character.
        let t = token.get(i).copied().unwrap_or(0);
        diff |= (fold_case(t) ^ fold_case(k)) as u64;
    }
    diff == 0
}

/// 1/0 per file: accepted if size >= 0 and it fits in the remaining quota.
/// Never modifies `sizes`; sums are done in i128 so nothing overflows.
pub fn accept_uploads(sizes: &[i64], quota: i64) -> Vec<i64> {
    let quota = quota as i128;
    let mut used: i128 = 0;
    let mut out = Vec::with_capacity(sizes.len());
    for &s in sizes {
        let s = s as i128;
        if s >= 0 && used + s <= quota {
            used += s;
            out.push(1);
        } else {
            out.push(0);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn t(s: &str) -> Vec<i64> {
        s.chars().map(|c| c as i64).collect()
    }

    #[test]
    fn normalize_examples() {
        assert_eq!(normalize_path(&t("/a//b/./c/../d/")), t("/a/b/d"));
        assert_eq!(normalize_path(&t("/../x/..")), t("/"));
        assert_eq!(normalize_path(&t("a/b")), t("/a/b"));
        assert_eq!(normalize_path(&t("/a/./b?x=/../y")), t("/a/b"));
        assert_eq!(normalize_path(&t("?x")), t("/"));
        assert_eq!(normalize_path(&t("/...")), t("/..."));
    }

    #[test]
    #[should_panic]
    fn normalize_empty_panics() {
        normalize_path(&[]);
    }

    #[test]
    #[should_panic]
    fn normalize_space_panics() {
        normalize_path(&t("/my docs/x"));
    }

    #[test]
    #[should_panic]
    fn normalize_non_ascii_panics() {
        normalize_path(&t("/résumé.pdf"));
    }

    #[test]
    fn link_examples() {
        assert!(link_ok(&t("k3Y"), &t("/s/k3Y/report.pdf")));
        assert!(link_ok(&t("k3Y"), &t("/s/k3y")));
        assert!(!link_ok(&t("k3Y"), &t("/s/k3Yz")));
        assert!(link_ok(&t("AbC9"), &t("/s/aBc9/x")));
        assert!(!link_ok(&t("ab"), &t("/s/a")));
        assert!(!link_ok(&t("ab"), &t("/S/ab")));
        assert!(!link_ok(&t("ab"), &t("/s/")));
        assert!(!link_ok(&t("ab"), &[]));
        assert!(!link_ok(&t("ab"), &[47, 115, 47, 97 + (1 << 40), 98]));
        assert!(!link_ok(&t("ab"), &[47, 115, 47, i64::MIN, i64::MAX]));
        assert!(!link_ok(&t("a"), &[47, 115, 47, 65 - 32]));
    }

    #[test]
    #[should_panic]
    fn link_empty_key_panics() {
        link_ok(&[], &t("/s/"));
    }

    #[test]
    #[should_panic]
    fn link_bad_key_panics() {
        link_ok(&t("a-b"), &t("/s/a-b"));
    }

    #[test]
    fn uploads_examples() {
        assert_eq!(accept_uploads(&[5, 0, 7, 3, -2], 9), vec![1, 1, 0, 1, 0]);
        assert_eq!(accept_uploads(&[0, 1], -1), vec![0, 0]);
        assert_eq!(accept_uploads(&[i64::MAX, i64::MAX], i64::MAX), vec![1, 0]);
        assert_eq!(accept_uploads(&[i64::MIN, 0], 0), vec![0, 1]);
        assert_eq!(accept_uploads(&[], 5), Vec::<i64>::new());
    }
}
