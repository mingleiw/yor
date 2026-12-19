// Task v02: glob_match

#[derive(Clone, Debug)]
enum GlobElem {
    Star1,
    Star2,
    Any,
    Lit(i64),
    Class(bool, Vec<(i64, i64)>),
}

fn parse_glob(pat: &[i64]) -> Option<Vec<GlobElem>> {
    let n = pat.len();
    let mut out = Vec::new();
    let mut i = 0;
    let bs = b'\\' as i64;
    while i < n {
        let c = pat[i];
        if c == b'*' as i64 {
            let mut j = i;
            while j < n && pat[j] == b'*' as i64 {
                j += 1;
            }
            out.push(if j - i >= 2 { GlobElem::Star2 } else { GlobElem::Star1 });
            i = j;
        } else if c == b'?' as i64 {
            out.push(GlobElem::Any);
            i += 1;
        } else if c == bs {
            if i + 1 >= n {
                return None;
            }
            out.push(GlobElem::Lit(pat[i + 1]));
            i += 2;
        } else if c == b'[' as i64 {
            i += 1;
            let mut neg = false;
            if i < n && pat[i] == b'!' as i64 {
                neg = true;
                i += 1;
            }
            let mut ranges: Vec<(i64, i64)> = Vec::new();
            let mut first = true;
            loop {
                if i >= n {
                    return None;
                }
                if pat[i] == b']' as i64 && !first {
                    i += 1;
                    break;
                }
                // read element x
                let x;
                if pat[i] == bs {
                    if i + 1 >= n {
                        return None;
                    }
                    x = pat[i + 1];
                    i += 2;
                } else {
                    x = pat[i];
                    i += 1;
                }
                first = false;
                // range?
                if i + 1 < n && pat[i] == b'-' as i64 && pat[i + 1] != b']' as i64 {
                    i += 1; // skip '-'
                    let y;
                    if pat[i] == bs {
                        if i + 1 >= n {
                            return None;
                        }
                        y = pat[i + 1];
                        i += 2;
                    } else {
                        y = pat[i];
                        i += 1;
                    }
                    if x > y {
                        return None;
                    }
                    ranges.push((x, y));
                } else {
                    ranges.push((x, x));
                }
            }
            out.push(GlobElem::Class(neg, ranges));
        } else {
            out.push(GlobElem::Lit(c));
            i += 1;
        }
    }
    Some(out)
}

pub fn glob_match(pat: &[i64], text: &[i64]) -> i64 {
    let elems = match parse_glob(pat) {
        Some(e) => e,
        None => return -1,
    };
    let m = text.len();
    let slash = b'/' as i64;
    let dot = b'.' as i64;
    let hidden: Vec<bool> = (0..m)
        .map(|i| text[i] == dot && (i == 0 || text[i - 1] == slash))
        .collect();
    let k = elems.len();
    // dp[e][t]: elems[e..] matches text[t..]
    let mut dp = vec![vec![false; m + 1]; k + 1];
    dp[k][m] = true;
    for e in (0..k).rev() {
        for t in (0..=m).rev() {
            let r = match &elems[e] {
                GlobElem::Star1 | GlobElem::Star2 => {
                    let double = matches!(elems[e], GlobElem::Star2);
                    // empty, or consume text[t] (if allowed) and stay
                    dp[e + 1][t]
                        || (t < m
                            && !hidden[t]
                            && (double || text[t] != slash)
                            && dp[e][t + 1])
                }
                GlobElem::Any => t < m && text[t] != slash && !hidden[t] && dp[e + 1][t + 1],
                GlobElem::Lit(c) => t < m && text[t] == *c && dp[e + 1][t + 1],
                GlobElem::Class(neg, ranges) => {
                    if t < m && text[t] != slash && !hidden[t] {
                        let ch = text[t];
                        let inset = ranges.iter().any(|&(a, b)| a <= ch && ch <= b);
                        (inset != *neg) && dp[e + 1][t + 1]
                    } else {
                        false
                    }
                }
            };
            dp[e][t] = r;
        }
    }
    if dp[0][0] {
        1
    } else {
        0
    }
}
