pub fn isbn13(s: &[i64]) -> i64 {
    let starts = |p: &str| -> bool {
        let pb = p.as_bytes();
        s.len() >= pb.len() && pb.iter().zip(s.iter()).all(|(&a, &b)| a as i64 == b)
    };
    // label: 0 none/"ISBN ", 10, 13
    let (label, body): (u32, &[i64]) = if starts("ISBN-10 ") {
        (10, &s[8..])
    } else if starts("ISBN-13 ") {
        (13, &s[8..])
    } else if starts("ISBN ") {
        (0, &s[5..])
    } else {
        (0, s)
    };
    let is_digit = |c: i64| (48..=57).contains(&c);
    let x = 'X' as i64;
    let hy = '-' as i64;
    let sp = ' ' as i64;
    let mut has_hy = false;
    let mut has_sp = false;
    for &c in body {
        if c == hy {
            has_hy = true;
        } else if c == sp {
            has_sp = true;
        } else if !(is_digit(c) || c == x) {
            return -1;
        }
    }
    if has_hy && has_sp {
        return -1;
    }
    let is_sep = |c: i64| c == hy || c == sp;
    let n = body.len();
    if n > 0 && (is_sep(body[0]) || is_sep(body[n - 1])) {
        return -1;
    }
    for w in body.windows(2) {
        if is_sep(w[0]) && is_sep(w[1]) {
            return -1;
        }
    }
    let groups: Vec<&[i64]> = body.split(|&c| is_sep(c)).collect();
    let t: Vec<i64> = body.iter().copied().filter(|&c| !is_sep(c)).collect();
    let len = t.len();
    if len != 10 && len != 13 {
        return -1;
    }
    for (i, &c) in t.iter().enumerate() {
        if c == x && !(len == 10 && i == 9) {
            return -1;
        }
    }
    if has_hy || has_sp {
        if len == 10 {
            if groups.len() != 4 || groups[3].len() != 1 {
                return -1;
            }
        } else if groups.len() != 5 || groups[0].len() != 3 || groups[4].len() != 1 {
            return -1;
        }
    }
    if (label == 10 && len != 10) || (label == 13 && len != 13) {
        return -4;
    }
    let val = |c: i64| if c == x { 10 } else { c - 48 };
    if len == 13 {
        let pre = (val(t[0]), val(t[1]), val(t[2]));
        if pre != (9, 7, 8) && pre != (9, 7, 9) {
            return -3;
        }
        let sum: i64 = t.iter().enumerate().map(|(i, &c)| val(c) * if i % 2 == 0 { 1 } else { 3 }).sum();
        if sum % 10 != 0 {
            return -2;
        }
        return t.iter().fold(0i64, |acc, &c| acc * 10 + val(c));
    }
    let sum: i64 = t.iter().enumerate().map(|(i, &c)| val(c) * (10 - i as i64)).sum();
    if sum % 11 != 0 {
        return -2;
    }
    let mut d: Vec<i64> = vec![9, 7, 8];
    d.extend(t[..9].iter().map(|&c| val(c)));
    let partial: i64 = d.iter().enumerate().map(|(i, &v)| v * if i % 2 == 0 { 1 } else { 3 }).sum();
    let check = (10 - partial % 10) % 10;
    d.push(check);
    d.iter().fold(0i64, |acc, &v| acc * 10 + v)
}

#[cfg(test)]
mod tests {
    use super::*;
    fn f(s: &str) -> i64 {
        isbn13(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    #[test]
    fn t() {
        assert_eq!(f("0306406152"), 9780306406157);
        assert_eq!(f("0-306-40615-2"), 9780306406157);
        assert_eq!(f("ISBN 0 306 40615 2"), 9780306406157);
        assert_eq!(f("ISBN-10 0-306-40615-2"), 9780306406157);
        assert_eq!(f("ISBN-13 0-306-40615-2"), -4);
        assert_eq!(f("978-0-306-40615-7"), 9780306406157);
        assert_eq!(f("ISBN-13 978-0-306-40615-7"), 9780306406157);
        assert_eq!(f("ISBN-10 978-0-306-40615-7"), -4);
        assert_eq!(f("978-0-306-40615-8"), -2);
        assert_eq!(f("977-0-306-40615-7"), -3);
        assert_eq!(f("ISBN-10 977-0-306-40615-7"), -4);
        assert_eq!(f("0-306-40615 2"), -1);
        assert_eq!(f("-0306406152"), -1);
        assert_eq!(f("0--306-406152"), -1);
        assert_eq!(f("0-306-406152"), -1);
        assert_eq!(f("0-306-4061-52"), -1);
        assert_eq!(f(""), -1);
        assert_eq!(f("ISBN "), -1);
        assert_eq!(f("ISBN"), -1);
        assert_eq!(f("isbn 0306406152"), -1);
        assert_eq!(f("080442957X"), 9780804429573);
        assert_eq!(f("X804429570"), -1);
        assert_eq!(f("030640615x"), -1);
        assert_eq!(f("0306406153"), -2);
        assert_eq!(f("ISBN  0306406152"), -1);
        assert_eq!(f("9780306406157"), 9780306406157);
        assert_eq!(f("97-80-306-40615-7"), -1);
    }
}
