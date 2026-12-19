fn is_digit(c: i64) -> bool {
    (48..=57).contains(&c)
}
fn is_letter(c: i64) -> bool {
    (65..=90).contains(&c) || (97..=122).contains(&c)
}
fn is_hex(c: i64) -> bool {
    is_digit(c) || (65..=70).contains(&c) || (97..=102).contains(&c)
}
fn is_ident_char(c: i64) -> bool {
    is_letter(c) || is_digit(c) || c == 95
}

fn at(s: &[i64], i: usize) -> i64 {
    if i < s.len() {
        s[i]
    } else {
        -1
    }
}

// D starting at j: returns end index (exclusive)
fn scan_d(s: &[i64], j: usize) -> Option<usize> {
    if !is_digit(at(s, j)) {
        return None;
    }
    let mut k = j + 1;
    loop {
        if is_digit(at(s, k)) {
            k += 1;
        } else if at(s, k) == 95 && is_digit(at(s, k + 1)) {
            k += 2;
        } else {
            break;
        }
    }
    Some(k)
}

fn scan_exp(s: &[i64], j: usize) -> Option<usize> {
    let c = at(s, j);
    if c != 'e' as i64 && c != 'E' as i64 {
        return None;
    }
    let mut k = j + 1;
    let c2 = at(s, k);
    if c2 == '+' as i64 || c2 == '-' as i64 {
        k += 1;
    }
    scan_d(s, k)
}

const OPS3: [&str; 3] = ["<<=", ">>=", "..."];
const OPS2: [&str; 16] = [
    "==", "!=", "<=", ">=", "&&", "||", "<<", ">>", "+=", "-=", "*=", "/=", "++", "--", "->", "::",
];
const OPS1: &str = "+-*/%=<>!&|^~(){}[];,.:";

fn matches_at(s: &[i64], i: usize, op: &str) -> bool {
    let b = op.as_bytes();
    if i + b.len() > s.len() {
        return false;
    }
    b.iter().enumerate().all(|(k, &ch)| s[i + k] == ch as i64)
}

pub fn tokenize(s: &[i64]) -> Vec<i64> {
    let n = s.len();
    let mut out = Vec::new();
    let mut i = 0usize;
    let keywords = ["if", "else", "while", "for", "return", "fn", "let"];
    while i < n {
        let c = s[i];
        if c == 32 || c == 9 || c == 10 || c == 13 {
            i += 1;
            continue;
        }
        if c == '/' as i64 && at(s, i + 1) == '/' as i64 {
            let mut j = i + 2;
            while j < n && s[j] != 10 {
                j += 1;
            }
            i = j;
            continue;
        }
        if c == '/' as i64 && at(s, i + 1) == '*' as i64 {
            let mut j = i + 2;
            let mut depth = 1i64;
            while j < n {
                if s[j] == '/' as i64 && at(s, j + 1) == '*' as i64 {
                    depth += 1;
                    j += 2;
                } else if s[j] == '*' as i64 && at(s, j + 1) == '/' as i64 {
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
        if is_letter(c) || c == 95 {
            let mut j = i + 1;
            while j < n && is_ident_char(s[j]) {
                j += 1;
            }
            let word: Vec<i64> = s[i..j].to_vec();
            let is_kw = keywords.iter().any(|k| {
                k.len() == word.len() && k.bytes().zip(word.iter()).all(|(a, &b)| a as i64 == b)
            });
            let kind = if is_kw { 2 } else { 1 };
            out.push(1000 * kind + (j - i) as i64);
            i = j;
            continue;
        }
        if is_digit(c) {
            // hex
            let mut hex_end: Option<usize> = None;
            if c == '0' as i64
                && (at(s, i + 1) == 'x' as i64 || at(s, i + 1) == 'X' as i64)
                && is_hex(at(s, i + 2))
            {
                let mut k = i + 3;
                loop {
                    if is_hex(at(s, k)) {
                        k += 1;
                    } else if at(s, k) == 95 && is_hex(at(s, k + 1)) {
                        k += 2;
                    } else {
                        break;
                    }
                }
                hex_end = Some(k);
            }
            let d1 = scan_d(s, i).unwrap();
            let mut float_end: Option<usize> = None;
            if at(s, d1) == '.' as i64 {
                if let Some(d2) = scan_d(s, d1 + 1) {
                    float_end = Some(scan_exp(s, d2).unwrap_or(d2));
                }
            } else if let Some(e) = scan_exp(s, d1) {
                float_end = Some(e);
            }
            let (end, kind, is_hex_num) = if let Some(h) = hex_end {
                (h, 3, true)
            } else if let Some(f) = float_end {
                (f, 4, false)
            } else {
                (d1, 3, false)
            };
            if is_ident_char(at(s, end)) {
                return vec![-1, i as i64];
            }
            if !is_hex_num {
                let digits = s[i..d1].iter().filter(|&&x| is_digit(x)).count();
                if digits >= 2 && c == '0' as i64 {
                    return vec![-1, i as i64];
                }
            }
            out.push(1000 * kind + (end - i) as i64);
            i = end;
            continue;
        }
        if c == '"' as i64 {
            let mut j = i + 1;
            loop {
                if j >= n {
                    return vec![-1, i as i64];
                }
                let ch = s[j];
                if ch == '"' as i64 {
                    break;
                }
                if ch == 10 || ch == 13 {
                    return vec![-1, j as i64];
                }
                if ch == '\\' as i64 {
                    if j + 1 >= n {
                        return vec![-1, i as i64];
                    }
                    let e = s[j + 1];
                    let simple = [b'n', b't', b'r', b'0', b'\\', b'"'];
                    if simple.iter().any(|&x| x as i64 == e) {
                        j += 2;
                        continue;
                    }
                    if e == 'x' as i64 && is_hex(at(s, j + 2)) && is_hex(at(s, j + 3)) {
                        j += 4;
                        continue;
                    }
                    return vec![-1, j as i64];
                }
                j += 1;
            }
            out.push(5000 + (j - i + 1) as i64);
            i = j + 1;
            continue;
        }
        let mut len = 0usize;
        if OPS3.iter().any(|op| matches_at(s, i, op)) {
            len = 3;
        } else if OPS2.iter().any(|op| matches_at(s, i, op)) {
            len = 2;
        } else if OPS1.bytes().any(|b| b as i64 == c) {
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
