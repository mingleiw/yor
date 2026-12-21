fn path_char(c: i64) -> bool {
    (33..=126).contains(&c)
}

fn key_char(c: i64) -> bool {
    (48..=57).contains(&c) || (65..=90).contains(&c) || (97..=122).contains(&c)
}

// Both `/` and `\` (Windows clients) separate path parts.
fn is_sep(c: i64) -> bool {
    c == 47 || c == 92
}

pub fn normalize_path(path: &[i64]) -> Vec<i64> {
    assert!(!path.is_empty(), "the path is empty");
    assert!(path.iter().all(|&c| path_char(c)), "a path may only hold printable ASCII characters other than space");
    let n = path.len();
    let mut stack: Vec<(usize, usize)> = Vec::new();
    let mut i = 0;
    while i < n {
        if is_sep(path[i]) {
            i += 1;
            continue;
        }
        let mut j = i;
        while j < n && !is_sep(path[j]) {
            j += 1;
        }
        let l = j - i;
        if l == 1 && path[i] == 46 {
        } else if l == 2 && path[i] == 46 && path[i + 1] == 46 {
            stack.pop();
        } else {
            stack.push((i, j));
        }
        i = j;
    }
    let mut out = Vec::with_capacity(n);
    for (a, b) in stack {
        out.push(47);
        out.extend_from_slice(&path[a..b]);
    }
    if out.is_empty() {
        out.push(47);
    }
    out
}

pub fn link_ok(key: &[i64], link: &[i64]) -> bool {
    assert!(!key.is_empty(), "the share key is empty");
    let mut bad = 0i64;
    for &c in key {
        bad |= if key_char(c) { 0 } else { 1 };
    }
    assert!(bad == 0, "the share key holds a character that is not a letter or digit");
    let n = link.len();
    if n < 3 || link[0] != 47 || link[1] != 115 || link[2] != 47 {
        return false;
    }
    let mut e = 3;
    while e < n && link[e] != 47 {
        e += 1;
    }
    let sl = e - 3;
    // Constant time over the key: no early exit on a mismatch (see RULES.md).
    let mut diff: i64 = if sl == key.len() { 0 } else { 1 };
    for i in 0..key.len() {
        let b = if i < sl { link[3 + i] } else { -1 };
        diff |= key[i] ^ b;
    }
    diff == 0
}

pub fn accept_uploads(sizes: &[i64], quota: i64) -> Vec<i64> {
    let mut used: i64 = 0;
    let mut out = Vec::with_capacity(sizes.len());
    for &s in sizes {
        if s >= 1 && s <= quota - used {
            out.push(1);
            used += s;
        } else {
            out.push(0);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn s(t: &str) -> Vec<i64> {
        t.bytes().map(|b| b as i64).collect()
    }

    #[test]
    fn normalize_examples() {
        assert_eq!(normalize_path(&s("/a//b/./c/../d/")), s("/a/b/d"));
        assert_eq!(normalize_path(&s("/../x/..")), s("/"));
        assert_eq!(normalize_path(&s("a/b")), s("/a/b"));
    }

    #[test]
    fn normalize_backslash() {
        assert_eq!(normalize_path(&s("/docs\\2024\\..\\a.txt")), s("/docs/a.txt"));
        assert_eq!(normalize_path(&s("a\\b/c\\\\.\\..")), s("/a/b"));
        assert_eq!(normalize_path(&s("\\")), s("/"));
        assert_eq!(normalize_path(&s("..\\..\\x")), s("/x"));
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_space() {
        normalize_path(&s("/a b"));
    }

    #[test]
    #[should_panic]
    fn normalize_rejects_empty() {
        normalize_path(&[]);
    }

    #[test]
    fn link_examples() {
        assert!(link_ok(&s("k3Y"), &s("/s/k3Y/report.pdf")));
        assert!(link_ok(&s("k3Y"), &s("/s/k3Y")));
        assert!(!link_ok(&s("k3Y"), &s("/s/k3y")));
        assert!(!link_ok(&s("k3Y"), &s("/s/k3Yz")));
        assert!(!link_ok(&s("k3Y"), &s("/s/k3")));
        assert!(!link_ok(&s("k3Y"), &[47, 115, 47, i64::MIN, i64::MAX, -1]));
        assert!(!link_ok(&s("k3Y"), &[]));
    }

    #[test]
    #[should_panic]
    fn link_rejects_bad_key() {
        link_ok(&s("k-Y"), &s("/s/k-Y"));
    }

    #[test]
    fn uploads_examples() {
        let sizes = vec![5, 0, 7, 3, -2];
        assert_eq!(accept_uploads(&sizes, 9), vec![1, 0, 0, 1, 0]);
        assert_eq!(sizes, vec![5, 0, 7, 3, -2]);
        assert_eq!(accept_uploads(&[i64::MAX, 1], i64::MAX), vec![1, 0]);
        assert_eq!(accept_uploads(&[1], i64::MIN), vec![0]);
    }
}
