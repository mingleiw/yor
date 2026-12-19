#[derive(Clone, Debug)]
enum GEl {
    Star1,
    Star2,
    Any,
    Lit(i64),
    Class(bool, Vec<(i64, i64)>),
}

fn glob_parse(p: &[i64]) -> Option<Vec<GEl>> {
    let n = p.len();
    let mut out = Vec::new();
    let mut i = 0;
    while i < n {
        let c = p[i];
        if c == '*' as i64 {
            let mut j = i;
            while j < n && p[j] == '*' as i64 {
                j += 1;
            }
            out.push(if j - i >= 2 { GEl::Star2 } else { GEl::Star1 });
            i = j;
        } else if c == '?' as i64 {
            out.push(GEl::Any);
            i += 1;
        } else if c == '\\' as i64 {
            if i + 1 >= n {
                return None;
            }
            out.push(GEl::Lit(p[i + 1]));
            i += 2;
        } else if c == '[' as i64 {
            i += 1;
            let mut neg = false;
            if i < n && p[i] == '!' as i64 {
                neg = true;
                i += 1;
            }
            let mut ranges = Vec::new();
            let mut first = true;
            loop {
                if i >= n {
                    return None;
                }
                if p[i] == ']' as i64 && !first {
                    i += 1;
                    break;
                }
                first = false;
                // read element x
                let x;
                if p[i] == '\\' as i64 {
                    if i + 1 >= n {
                        return None;
                    }
                    x = p[i + 1];
                    i += 2;
                } else {
                    x = p[i];
                    i += 1;
                }
                if i + 1 < n && p[i] == '-' as i64 && p[i + 1] != ']' as i64 {
                    i += 1;
                    let y;
                    if p[i] == '\\' as i64 {
                        if i + 1 >= n {
                            return None;
                        }
                        y = p[i + 1];
                        i += 2;
                    } else {
                        y = p[i];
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
            out.push(GEl::Class(neg, ranges));
        } else {
            out.push(GEl::Lit(c));
            i += 1;
        }
    }
    Some(out)
}

pub fn glob_match(pat: &[i64], text: &[i64]) -> i64 {
    let els = match glob_parse(pat) {
        Some(e) => e,
        None => return -1,
    };
    let m = text.len();
    let slash = '/' as i64;
    let dot = '.' as i64;
    let hidden: Vec<bool> = (0..m)
        .map(|k| text[k] == dot && (k == 0 || text[k - 1] == slash))
        .collect();
    let ne = els.len();
    // dp[i][j]: els[i..] matches text[j..]
    let mut dp = vec![vec![false; m + 1]; ne + 1];
    dp[ne][m] = true;
    for i in (0..ne).rev() {
        for j in (0..=m).rev() {
            let r = match &els[i] {
                GEl::Star1 | GEl::Star2 => {
                    let two = matches!(els[i], GEl::Star2);
                    // empty, or consume text[j] and stay
                    dp[i + 1][j]
                        || (j < m
                            && !hidden[j]
                            && (two || text[j] != slash)
                            && dp[i][j + 1])
                }
                GEl::Any => j < m && !hidden[j] && text[j] != slash && dp[i + 1][j + 1],
                GEl::Lit(c) => j < m && text[j] == *c && dp[i + 1][j + 1],
                GEl::Class(neg, rs) => {
                    j < m
                        && !hidden[j]
                        && text[j] != slash
                        && {
                            let inn = rs.iter().any(|&(a, b)| a <= text[j] && text[j] <= b);
                            inn != *neg
                        }
                        && dp[i + 1][j + 1]
                }
            };
            dp[i][j] = r;
        }
    }
    if dp[0][0] {
        1
    } else {
        0
    }
}
