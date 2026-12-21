const SLASH: i64 = 47;
const DOT: i64 = 46;

/// Canonical form of an upload path. Panics on an empty path or on any
/// character outside printable ASCII without space (33..=126).
pub fn normalize_path(path: &[i64]) -> Vec<i64> {
    if path.is_empty() {
        panic!("normalize_path: empty path");
    }
    if path.iter().any(|&c| !(33..=126).contains(&c)) {
        panic!("normalize_path: path holds a character outside 33..126");
    }

    // Kept parts as (start, end) ranges into `path`; push/pop are O(1),
    // so the whole function is linear in len(path).
    let mut kept: Vec<(usize, usize)> = Vec::new();
    let mut start = 0;
    while start <= path.len() {
        let end = path[start..]
            .iter()
            .position(|&c| c == SLASH)
            .map_or(path.len(), |p| start + p);
        let part = &path[start..end];
        if part == [DOT, DOT] {
            kept.pop();
        } else if !part.is_empty() && part != [DOT] {
            kept.push((start, end));
        }
        start = end + 1;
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

/// True if `link` is `/s/<key>` or `/s/<key>/...`.
/// The comparison with `key` always touches every key position and never
/// branches on a key character, so timing does not reveal where a mismatch is.
pub fn link_ok(key: &[i64], link: &[i64]) -> bool {
    if link.len() < 3 || link[0] != SLASH || link[1] != 115 || link[2] != SLASH {
        return false;
    }
    let token = &link[3..];
    let token_len = token.iter().position(|&c| c == SLASH).unwrap_or(token.len());

    let mut diff: i64 = (token_len != key.len()) as i64;
    for (i, &k) in key.iter().enumerate() {
        // Past the token's end, compare against the slash that ended it (or 0);
        // neither can equal an alphanumeric key character.
        let t = if i < token_len { token[i] } else { 0 };
        diff |= std::hint::black_box(k ^ t);
    }
    std::hint::black_box(diff) == 0
}

/// 1 for each accepted file, 0 for each rejected one, in order.
/// Returns a new list; `sizes` is not modified.
pub fn accept_uploads(sizes: &[i64], quota: i64) -> Vec<i64> {
    let mut used: i128 = 0;
    sizes
        .iter()
        .map(|&size| {
            if size >= 1 && used + size as i128 <= quota as i128 {
                used += size as i128;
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

    fn s(text: &str) -> Vec<i64> {
        text.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn normalize_examples() {
        assert_eq!(normalize_path(&s("/a//b/./c/../d/")), s("/a/b/d"));
        assert_eq!(normalize_path(&s("/../x/..")), s("/"));
        assert_eq!(normalize_path(&s("a/b")), s("/a/b"));
        assert_eq!(normalize_path(&s("/")), s("/"));
        assert_eq!(normalize_path(&s("...")), s("/..."));
        assert_eq!(normalize_path(&s("a/.../..")), s("/a"));
        assert_eq!(normalize_path(&s("//..//..//a")), s("/a"));
    }

    #[test]
    fn normalize_long_path_is_fast() {
        let long = s(&"a/".repeat(200_000));
        assert_eq!(normalize_path(&long).len(), 400_000);
        let ups = s(&"../".repeat(200_000));
        assert_eq!(normalize_path(&ups), s("/"));
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_empty() {
        normalize_path(&[]);
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_space() {
        normalize_path(&s("/a b"));
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_non_ascii() {
        normalize_path(&[47, 200]);
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_negative() {
        normalize_path(&[47, -1]);
    }

    #[test]
    fn link_examples() {
        assert!(link_ok(&s("k3Y"), &s("/s/k3Y/report.pdf")));
        assert!(link_ok(&s("k3Y"), &s("/s/k3Y")));
        assert!(link_ok(&s("k3Y"), &s("/s/k3Y/")));
        assert!(!link_ok(&s("k3Y"), &s("/s/k3y")));
        assert!(!link_ok(&s("k3Y"), &s("/s/k3Yz")));
        assert!(!link_ok(&s("k3Y"), &s("/s/k3")));
        assert!(!link_ok(&s("k3Y"), &s("/s/")));
        assert!(!link_ok(&s("k3Y"), &s("/s")));
        assert!(!link_ok(&s("k3Y"), &s("/t/k3Y")));
        assert!(!link_ok(&s("k3Y"), &[]));
        assert!(!link_ok(&s("k"), &[47, 115, 47, 107 + (1i64 << 40)]));
        assert!(!link_ok(&s("k"), &[47, 115, 47, i64::MIN]));
    }

    #[test]
    fn upload_examples() {
        let sizes = vec![5, 0, 7, 3, -2];
        assert_eq!(accept_uploads(&sizes, 9), vec![1, 0, 0, 1, 0]);
        assert_eq!(sizes, vec![5, 0, 7, 3, -2]);
        assert_eq!(accept_uploads(&[1, 2], -5), vec![0, 0]);
        assert_eq!(accept_uploads(&[], 10), Vec::<i64>::new());
        assert_eq!(
            accept_uploads(&[i64::MAX, 1, i64::MAX], i64::MAX),
            vec![1, 0, 0]
        );
        assert_eq!(accept_uploads(&[1, i64::MAX], i64::MAX), vec![1, 0]);
        assert_eq!(accept_uploads(&[i64::MIN, 3], 3), vec![0, 1]);
    }
}
