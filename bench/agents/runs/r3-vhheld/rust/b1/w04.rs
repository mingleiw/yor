// Task w04: tokenize

fn w04_at(s: &[i64], i: usize) -> i64 {
    if i < s.len() {
        s[i]
    } else {
        -1
    }
}

fn w04_is_digit(c: i64) -> bool {
    (b'0' as i64..=b'9' as i64).contains(&c)
}

fn w04_is_letter(c: i64) -> bool {
    (b'a' as i64..=b'z' as i64).contains(&c) || (b'A' as i64..=b'Z' as i64).contains(&c)
}

fn w04_is_hex(c: i64) -> bool {
    w04_is_digit(c)
        || (b'a' as i64..=b'f' as i64).contains(&c)
        || (b'A' as i64..=b'F' as i64).contains(&c)
}

fn w04_is_ident(c: i64) -> bool {
    w04_is_letter(c) || w04_is_digit(c) || c == b'_' as i64
}

// Parse a run "x (_? x)*" of chars satisfying f, starting at i (s[i] must satisfy f).
fn w04_run(s: &[i64], i: usize, f: fn(i64) -> bool) -> usize {
    let mut j = i + 1;
    loop {
        if f(w04_at(s, j)) {
            j += 1;
        } else if w04_at(s, j) == b'_' as i64 && f(w04_at(s, j + 1)) {
            j += 2;
        } else {
            break;
        }
    }
    j
}

// Exponent starting at i: returns end if valid.
fn w04_exp(s: &[i64], i: usize) -> Option<usize> {
    let c = w04_at(s, i);
    if c != b'e' as i64 && c != b'E' as i64 {
        return None;
    }
    let mut j = i + 1;
    let sc = w04_at(s, j);
    if sc == b'+' as i64 || sc == b'-' as i64 {
        j += 1;
    }
    if w04_is_digit(w04_at(s, j)) {
        Some(w04_run(s, j, w04_is_digit))
    } else {
        None
    }
}

// Returns Ok((end, kind)) or Err(()) for a number starting at digit index i.
fn w04_number(s: &[i64], i: usize) -> Result<(usize, i64), ()> {
    let c0 = s[i];
    let c1 = w04_at(s, i + 1);
    // hexadecimal
    if c0 == b'0' as i64 && (c1 == b'x' as i64 || c1 == b'X' as i64) && w04_is_hex(w04_at(s, i + 2))
    {
        let end = w04_run(s, i + 2, w04_is_hex);
        if w04_is_ident(w04_at(s, end)) {
            return Err(());
        }
        return Ok((end, 3));
    }
    let d1 = w04_run(s, i, w04_is_digit);
    let mut end = d1;
    let mut kind = 3;
    if w04_at(s, d1) == b'.' as i64 && w04_is_digit(w04_at(s, d1 + 1)) {
        let d2 = w04_run(s, d1 + 1, w04_is_digit);
        end = w04_exp(s, d2).unwrap_or(d2);
        kind = 4;
    } else if let Some(e) = w04_exp(s, d1) {
        end = e;
        kind = 4;
    }
    if w04_is_ident(w04_at(s, end)) {
        return Err(());
    }
    if c0 == b'0' as i64 && d1 - i > 1 {
        return Err(());
    }
    Ok((end, kind))
}

const W04_OPS3: [&str; 3] = ["<<=", ">>=", "..."];
const W04_OPS2: [&str; 16] = [
    "==", "!=", "<=", ">=", "&&", "||", "<<", ">>", "+=", "-=", "*=", "/=", "++", "--", "->", "::",
];
const W04_OPS1: &str = "+-*/%=<>!&|^~(){}[];,.:";

fn w04_match_op(s: &[i64], i: usize, op: &str) -> bool {
    op.bytes()
        .enumerate()
        .all(|(k, b)| w04_at(s, i + k) == b as i64)
}

pub fn tokenize(s: &[i64]) -> Vec<i64> {
    let n = s.len();
    let mut out = Vec::new();
    let mut i = 0usize;
    let slash = b'/' as i64;
    let star = b'*' as i64;
    while i < n {
        let c = s[i];
        if c == 32 || c == 9 || c == 10 || c == 13 {
            i += 1;
            continue;
        }
        if c == slash && w04_at(s, i + 1) == slash {
            let mut j = i + 2;
            while j < n && s[j] != 10 {
                j += 1;
            }
            i = j;
            continue;
        }
        if c == slash && w04_at(s, i + 1) == star {
            let mut depth = 1usize;
            let mut j = i + 2;
            while j < n {
                if s[j] == slash && w04_at(s, j + 1) == star {
                    depth += 1;
                    j += 2;
                } else if s[j] == star && w04_at(s, j + 1) == slash {
                    depth -= 1;
                    j += 2;
                    if depth == 0 {
                        break;
                    }
                } else {
                    j += 1;
                }
            }
            if depth > 0 {
                return vec![-1, i as i64];
            }
            i = j;
            continue;
        }
        if w04_is_letter(c) || c == b'_' as i64 {
            let mut j = i + 1;
            while j < n && w04_is_ident(s[j]) {
                j += 1;
            }
            let word: Vec<u8> = s[i..j].iter().map(|&x| x as u8).collect();
            let kw = matches!(
                &word[..],
                b"if" | b"else" | b"while" | b"for" | b"return" | b"fn" | b"let"
            );
            out.push(if kw { 2000 } else { 1000 } + (j - i) as i64);
            i = j;
            continue;
        }
        if w04_is_digit(c) {
            match w04_number(s, i) {
                Ok((end, kind)) => {
                    out.push(kind * 1000 + (end - i) as i64);
                    i = end;
                }
                Err(()) => return vec![-1, i as i64],
            }
            continue;
        }
        if c == b'"' as i64 {
            let q = i;
            let mut j = i + 1;
            loop {
                if j >= n {
                    return vec![-1, q as i64];
                }
                let ch = s[j];
                if ch == b'"' as i64 {
                    j += 1;
                    break;
                }
                if ch == 10 || ch == 13 {
                    return vec![-1, j as i64];
                }
                if ch == b'\\' as i64 {
                    if j + 1 >= n {
                        return vec![-1, q as i64];
                    }
                    let e = s[j + 1];
                    let simple = [b'n', b't', b'r', b'0', b'\\', b'"'];
                    if simple.iter().any(|&b| b as i64 == e) {
                        j += 2;
                    } else if e == b'x' as i64
                        && w04_is_hex(w04_at(s, j + 2))
                        && w04_is_hex(w04_at(s, j + 3))
                    {
                        j += 4;
                    } else {
                        return vec![-1, j as i64];
                    }
                    continue;
                }
                j += 1;
            }
            out.push(5000 + (j - q) as i64);
            i = j;
            continue;
        }
        let mut len = 0usize;
        if W04_OPS3.iter().any(|op| w04_match_op(s, i, op)) {
            len = 3;
        } else if W04_OPS2.iter().any(|op| w04_match_op(s, i, op)) {
            len = 2;
        } else if W04_OPS1.bytes().any(|b| b as i64 == c) {
            len = 1;
        }
        if len == 0 {
            return vec![-1, i as i64];
        }
        out.push(6000 + len as i64);
        i += len;
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn t(s: &str) -> Vec<i64> {
        tokenize(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }

    #[test]
    fn basics() {
        assert_eq!(t(""), Vec::<i64>::new());
        assert_eq!(t("  \t\r\n"), Vec::<i64>::new());
        assert_eq!(t("let x = 10;"), vec![2003, 1001, 6001, 3002, 6001]);
        assert_eq!(t("iff _a1 fn"), vec![1003, 1003, 2002]);
        assert_eq!(t("1."), vec![3001, 6001]);
        assert_eq!(t("1.e5"), vec![3001, 6001, 1002]);
        assert_eq!(t(".5"), vec![6001, 3001]);
        assert_eq!(t("1...2"), vec![3001, 6003, 3001]);
        assert_eq!(t("1.5e-3"), vec![4006]);
        assert_eq!(t("1e5"), vec![4003]);
        assert_eq!(t("1_000.0_1E+1_0"), vec![4014]);
        assert_eq!(t("0x1F_a"), vec![3006]);
        assert_eq!(t("0X0"), vec![3003]);
        assert_eq!(t("0x_1"), vec![-1, 0]);
        assert_eq!(t("0x"), vec![-1, 0]);
        assert_eq!(t("0x1_"), vec![-1, 0]);
        assert_eq!(t("0x1g"), vec![-1, 0]);
        assert_eq!(t("00x1"), vec![-1, 0]);
        assert_eq!(t("0_1"), vec![-1, 0]);
        assert_eq!(t("00.5"), vec![-1, 0]);
        assert_eq!(t("0.5"), vec![4003]);
        assert_eq!(t("0e5"), vec![4003]);
        assert_eq!(t("0"), vec![3001]);
        assert_eq!(t("01"), vec![-1, 0]);
        assert_eq!(t("1e"), vec![-1, 0]);
        assert_eq!(t("1e+"), vec![-1, 0]);
        assert_eq!(t("1e+x"), vec![-1, 0]);
        assert_eq!(t("1_"), vec![-1, 0]);
        assert_eq!(t("1__0"), vec![-1, 0]);
        assert_eq!(t("1.5_"), vec![-1, 0]);
        assert_eq!(t("1.5.5"), vec![4003, 6001, 3001]);
        assert_eq!(t("x 12a"), vec![-1, 2]);
        assert_eq!(t("1.0e"), vec![-1, 0]);
        assert_eq!(t("0.0e05"), vec![4006]);
        assert_eq!(t("00e5"), vec![-1, 0]);
    }

    #[test]
    fn comments_ops() {
        assert_eq!(t("a // b\nc"), vec![1001, 1001]);
        assert_eq!(t("a /* b /* c */ d */ e"), vec![1001, 1001]);
        assert_eq!(t("a /*/"), vec![-1, 2]);
        assert_eq!(t("/* */*/"), vec![6001, 6001]);
        assert_eq!(t("/**/"), Vec::<i64>::new());
        assert_eq!(t("<<= >>= ... << <= < -> :: : /= /"), vec![6003, 6003, 6003, 6002, 6002, 6001, 6002, 6002, 6001, 6002, 6001]);
        assert_eq!(t("a@"), vec![-1, 1]);
        assert_eq!(t("#"), vec![-1, 0]);
        assert_eq!(t("..")[..], [6001, 6001]);
        assert_eq!(t("<<<="), vec![6002, 6002]);
        assert_eq!(t("+++"), vec![6002, 6001]);
        assert_eq!(t("//"), Vec::<i64>::new());
        assert_eq!(t("/*"), vec![-1, 0]);
    }

    #[test]
    fn strings() {
        assert_eq!(t("\"\""), vec![5002]);
        assert_eq!(t("\"ab\\n\\x4F\\\"\""), vec![5012]);
        assert_eq!(t("\"ab"), vec![-1, 0]);
        assert_eq!(t("x \"ab\\"), vec![-1, 2]);
        assert_eq!(t("\"a\nb\""), vec![-1, 2]);
        assert_eq!(t("\"a\\q\""), vec![-1, 2]);
        assert_eq!(t("\"a\\x4\""), vec![-1, 2]);
        assert_eq!(t("\"a\\x4g\""), vec![-1, 2]);
        assert_eq!(t("\"a\\q"), vec![-1, 2]);
        assert_eq!(t("\"a\\\n\""), vec![-1, 2]);
        assert_eq!(t("\"\\\\\""), vec![5004]);
        assert_eq!(t("\"\\0\\t\\r\""), vec![5008]);
    }
}
