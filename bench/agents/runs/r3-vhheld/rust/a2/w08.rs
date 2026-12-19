pub fn isbn13(s: &[i64]) -> i64 {
    fn starts_with(s: &[i64], p: &str) -> bool {
        let pb = p.as_bytes();
        s.len() >= pb.len() && s.iter().zip(pb.iter()).all(|(&a, &b)| a == b as i64)
    }
    // label: 0 none/"ISBN ", 10, 13
    let (label, body): (u32, &[i64]) = if starts_with(s, "ISBN ") {
        (0, &s[5..])
    } else if starts_with(s, "ISBN-10 ") {
        (10, &s[8..])
    } else if starts_with(s, "ISBN-13 ") {
        (13, &s[8..])
    } else {
        (0, s)
    };

    // Format checks
    let is_digit = |c: i64| (48..=57).contains(&c);
    let is_sep = |c: i64| c == 45 || c == 32;
    let mut has_hyphen = false;
    let mut has_space = false;
    for &c in body {
        if c == 45 {
            has_hyphen = true;
        } else if c == 32 {
            has_space = true;
        } else if !(is_digit(c) || c == 88) {
            return -1;
        }
    }
    if has_hyphen && has_space {
        return -1;
    }
    if body.is_empty() {
        return -1;
    }
    if is_sep(body[0]) || is_sep(body[body.len() - 1]) {
        return -1;
    }
    for w in body.windows(2) {
        if is_sep(w[0]) && is_sep(w[1]) {
            return -1;
        }
    }
    let groups: Vec<&[i64]> = body.split(|&c| is_sep(c)).collect();
    let t: Vec<i64> = body.iter().copied().filter(|&c| !is_sep(c)).collect();
    let n = t.len();
    if n != 10 && n != 13 {
        return -1;
    }
    for (k, &c) in t.iter().enumerate() {
        if c == 88 && !(n == 10 && k == 9) {
            return -1;
        }
    }
    if groups.len() > 1 {
        if n == 10 {
            if groups.len() != 4 || groups[3].len() != 1 {
                return -1;
            }
        } else if groups.len() != 5 || groups[0].len() != 3 || groups[4].len() != 1 {
            return -1;
        }
    }
    // Label
    if (label == 10 && n != 10) || (label == 13 && n != 13) {
        return -4;
    }
    let val = |c: i64| if c == 88 { 10 } else { c - 48 };
    if n == 13 {
        let pre: Vec<i64> = t[..3].iter().map(|&c| val(c)).collect();
        if pre != [9, 7, 8] && pre != [9, 7, 9] {
            return -3;
        }
        let sum: i64 = t
            .iter()
            .enumerate()
            .map(|(k, &c)| val(c) * if k % 2 == 0 { 1 } else { 3 })
            .sum();
        if sum % 10 != 0 {
            return -2;
        }
        return t.iter().fold(0i64, |acc, &c| acc * 10 + val(c));
    }
    let sum: i64 = t
        .iter()
        .enumerate()
        .map(|(k, &c)| val(c) * (10 - k as i64))
        .sum();
    if sum % 11 != 0 {
        return -2;
    }
    let mut d: Vec<i64> = vec![9, 7, 8];
    d.extend(t[..9].iter().map(|&c| val(c)));
    let partial: i64 = d
        .iter()
        .enumerate()
        .map(|(k, &x)| x * if k % 2 == 0 { 1 } else { 3 })
        .sum();
    let check = (10 - partial % 10) % 10;
    d.push(check);
    d.iter().fold(0i64, |acc, &x| acc * 10 + x)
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
        assert_eq!(f("ISBN 0-306-40615-2"), 9780306406157);
        assert_eq!(f("ISBN-10 0 306 40615 2"), 9780306406157);
        assert_eq!(f("ISBN-13 0306406152"), -4);
        assert_eq!(f("978-0-306-40615-7"), 9780306406157);
        assert_eq!(f("ISBN-13 978-0-306-40615-7"), 9780306406157);
        assert_eq!(f("ISBN-10 978-0-306-40615-7"), -4);
        assert_eq!(f("978-0-306-40615-8"), -2);
        assert_eq!(f("977-0-306-40615-7"), -3);
        assert_eq!(f("ISBN-10 977-0-306-40615-7"), -4);
        assert_eq!(f("0306406153"), -2);
        assert_eq!(f("080442957X"), 9780804429573);
        assert_eq!(f("X804429570"), -1);
        assert_eq!(f("978030640615X"), -1);
        assert_eq!(f(""), -1);
        assert_eq!(f("ISBN "), -1);
        assert_eq!(f("ISBN"), -1);
        assert_eq!(f("isbn 0306406152"), -1);
        assert_eq!(f("0-306 40615-2"), -1);
        assert_eq!(f("-0306406152"), -1);
        assert_eq!(f("0306406152-"), -1);
        assert_eq!(f("0--306406152"), -1);
        assert_eq!(f("0-306-406152"), -1);
        assert_eq!(f("0-306-4061-52"), -1);
        assert_eq!(f("97-80-306-40615-7"), -1);
        assert_eq!(f("030640615"), -1);
        assert_eq!(f("ISBN  0306406152"), -1);
        assert_eq!(f("ISBN 0306406152 "), -1);
        assert_eq!(f("080442957x"), -1);
        assert_eq!(f("9790000000001"), 9790000000001);
        assert_eq!(f("0000000000"), 9780000000002);
    }
}
