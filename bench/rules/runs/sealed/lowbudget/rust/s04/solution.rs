const SLASH: i64 = 47;
const DOT: i64 = 46;

/// Canonical form of an upload path. Panics on an empty path or a character outside 33..126.
pub fn normalize_path(path: &[i64]) -> Vec<i64> {
    if path.is_empty() {
        panic!("normalize_path: empty path");
    }
    if path.iter().any(|&c| !(33..=126).contains(&c)) {
        panic!("normalize_path: path holds a character outside 33..126");
    }
    // Kept parts as (start, end) ranges into `path`; O(len(path)) overall.
    let mut kept: Vec<(usize, usize)> = Vec::new();
    let mut start = 0;
    for i in 0..=path.len() {
        if i == path.len() || path[i] == SLASH {
            let part = &path[start..i];
            if part == [DOT, DOT] {
                kept.pop();
            } else if !part.is_empty() && part != [DOT] {
                kept.push((start, i));
            }
            start = i + 1;
        }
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

/// True if `link` is `/s/<key>` or `/s/<key>/...`. Constant time in the key's contents.
/// Panics (without revealing the key) on an empty key or a non-alphanumeric key character.
pub fn link_ok(key: &[i64], link: &[i64]) -> bool {
    // Branch-free validation: non-short-circuit `&` / `|` so no branch depends on a key character.
    let mut bad = key.is_empty();
    for &c in key {
        let digit = (c >= 48) & (c <= 57);
        let upper = (c >= 65) & (c <= 90);
        let lower = (c >= 97) & (c <= 122);
        bad |= !(digit | upper | lower);
    }
    if bad {
        panic!("link_ok: invalid share key");
    }
    if link.len() < 3 || link[0] != SLASH || link[1] != 115 || link[2] != SLASH {
        return false;
    }
    let rest = &link[3..];
    let token_len = rest.iter().position(|&c| c == SLASH).unwrap_or(rest.len());
    let token = &rest[..token_len];
    // Compare every key position; never stop at the first mismatch.
    let mut diff: u64 = (token_len != key.len()) as u64;
    for i in 0..key.len() {
        let t = if i < token_len { token[i] } else { -1 };
        diff |= (key[i] ^ t) as u64;
    }
    diff == 0
}

/// 1 for each accepted file, 0 for each rejected one. Never modifies `sizes`; O(len(sizes)).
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

    fn codes(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn normalize_examples() {
        assert_eq!(normalize_path(&codes("/a//b/./c/../d/")), codes("/a/b/d"));
        assert_eq!(normalize_path(&codes("/../x/..")), codes("/"));
        assert_eq!(normalize_path(&codes("a/b")), codes("/a/b"));
        assert_eq!(normalize_path(&codes("/...")), codes("/..."));
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_space() {
        normalize_path(&codes("/a b"));
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_empty() {
        normalize_path(&[]);
    }

    #[test]
    fn link_examples() {
        assert!(link_ok(&codes("k3Y"), &codes("/s/k3Y/report.pdf")));
        assert!(link_ok(&codes("k3Y"), &codes("/s/k3Y")));
        assert!(!link_ok(&codes("k3Y"), &codes("/s/k3y")));
        assert!(!link_ok(&codes("k3Y"), &codes("/s/k3Yz")));
        assert!(!link_ok(&codes("k3Y"), &codes("/s/k3")));
        assert!(!link_ok(&codes("k3Y"), &[]));
        assert!(!link_ok(&codes("k3Y"), &[47, 115, 47, i64::MIN, i64::MAX, -1]));
    }

    #[test]
    #[should_panic]
    fn link_rejects_bad_key() {
        link_ok(&codes("k-3"), &codes("/s/k-3"));
    }

    #[test]
    fn uploads_examples() {
        let sizes = vec![5, 0, 7, 3, -2];
        assert_eq!(accept_uploads(&sizes, 9), vec![1, 0, 0, 1, 0]);
        assert_eq!(sizes, vec![5, 0, 7, 3, -2]);
        assert_eq!(accept_uploads(&[i64::MAX, i64::MAX, 1], i64::MAX), vec![1, 0, 0]);
        assert_eq!(accept_uploads(&[1, 2], -5), vec![0, 0]);
        assert_eq!(accept_uploads(&[], 5), Vec::<i64>::new());
    }
}
