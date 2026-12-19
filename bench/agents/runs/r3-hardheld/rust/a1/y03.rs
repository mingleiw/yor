const MIN: i128 = i64::MIN as i128;
const MAX: i128 = i64::MAX as i128;

enum Tok {
    Lit(Option<i128>), // None => out of range
    Op(u8),
}

fn classify(t: &[i64]) -> Option<Tok> {
    if t.len() == 1 {
        let c = t[0];
        for &op in b"+-*/%" {
            if c == op as i64 {
                return Some(Tok::Op(op));
            }
        }
    }
    let (neg, digits) = if !t.is_empty() && t[0] == b'-' as i64 {
        (true, &t[1..])
    } else {
        (false, t)
    };
    if digits.is_empty() {
        return None;
    }
    let mut v: i128 = 0;
    let mut overflow = false;
    for &c in digits {
        if !(b'0' as i64..=b'9' as i64).contains(&c) {
            return None;
        }
        if !overflow {
            v = v * 10 + (c - b'0' as i64) as i128;
            if v > MAX + 1 {
                overflow = true;
            }
        }
    }
    if overflow {
        return Some(Tok::Lit(None));
    }
    let v = if neg { -v } else { v };
    if v < MIN || v > MAX {
        return Some(Tok::Lit(None));
    }
    Some(Tok::Lit(Some(v)))
}

fn floor_div(a: i128, b: i128) -> i128 {
    let q = a / b;
    if (a % b != 0) && ((a < 0) != (b < 0)) {
        q - 1
    } else {
        q
    }
}

pub fn rpn(s: &[i64]) -> Vec<i64> {
    let mut stack: Vec<i128> = Vec::new();
    for tok in s.split(|&c| c == 32) {
        match classify(tok) {
            None => return vec![1, 0],
            Some(Tok::Lit(None)) => return vec![3, 0],
            Some(Tok::Lit(Some(v))) => stack.push(v),
            Some(Tok::Op(op)) => {
                if stack.len() < 2 {
                    return vec![1, 0];
                }
                let b = stack.pop().unwrap();
                let a = stack.pop().unwrap();
                let r = match op {
                    b'+' => a + b,
                    b'-' => a - b,
                    b'*' => a * b,
                    b'/' | b'%' => {
                        if b == 0 {
                            return vec![2, 0];
                        }
                        let q = floor_div(a, b);
                        if op == b'/' {
                            q
                        } else {
                            a - b * q
                        }
                    }
                    _ => unreachable!(),
                };
                if r < MIN || r > MAX {
                    return vec![3, 0];
                }
                stack.push(r);
            }
        }
    }
    if stack.len() != 1 {
        return vec![1, 0];
    }
    vec![0, stack[0] as i64]
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> {
        s.bytes().map(|c| c as i64).collect()
    }
    #[test]
    fn t() {
        assert_eq!(rpn(&v("")), vec![1, 0]);
        assert_eq!(rpn(&v("3 4 +")), vec![0, 7]);
        assert_eq!(rpn(&v("-7 2 /")), vec![0, -4]);
        assert_eq!(rpn(&v("-7 2 %")), vec![0, 1]);
        assert_eq!(rpn(&v("7 -2 %")), vec![0, -1]);
        assert_eq!(rpn(&v("7 -2 /")), vec![0, -4]);
        assert_eq!(rpn(&v("1 0 /")), vec![2, 0]);
        assert_eq!(rpn(&v("1 0 %")), vec![2, 0]);
        assert_eq!(rpn(&v("1  2 +")), vec![1, 0]);
        assert_eq!(rpn(&v(" 1")), vec![1, 0]);
        assert_eq!(rpn(&v("1 ")), vec![1, 0]);
        assert_eq!(rpn(&v("1 2")), vec![1, 0]);
        assert_eq!(rpn(&v("+")), vec![1, 0]);
        assert_eq!(rpn(&v("-")), vec![1, 0]);
        assert_eq!(rpn(&v("-0")), vec![0, 0]);
        assert_eq!(rpn(&v("0007")), vec![0, 7]);
        assert_eq!(rpn(&v("+5")), vec![1, 0]);
        assert_eq!(rpn(&v("--5")), vec![1, 0]);
        assert_eq!(rpn(&v("9223372036854775807")), vec![0, i64::MAX]);
        assert_eq!(rpn(&v("9223372036854775808")), vec![3, 0]);
        assert_eq!(rpn(&v("-9223372036854775808")), vec![0, i64::MIN]);
        assert_eq!(rpn(&v("-9223372036854775809")), vec![3, 0]);
        assert_eq!(rpn(&v("-0000000000000000000000000000000000000000000000000009223372036854775808")), vec![0, i64::MIN]);
        assert_eq!(rpn(&v("99999999999999999999999999999999999999999999999999999999999999999 x")), vec![3, 0]);
        assert_eq!(rpn(&v("1 x")), vec![1, 0]);
        assert_eq!(rpn(&v("-9223372036854775808 -1 /")), vec![3, 0]);
        assert_eq!(rpn(&v("-9223372036854775808 -1 %")), vec![0, 0]);
        assert_eq!(rpn(&v("9223372036854775807 1 +")), vec![3, 0]);
        assert_eq!(rpn(&v("9223372036854775807 9223372036854775807 *")), vec![3, 0]);
        assert_eq!(rpn(&v("1 0 / x")), vec![2, 0]);
        assert_eq!(rpn(&v("1 +")), vec![1, 0]);
        assert_eq!(rpn(&v("2 3 4 * -")), vec![0, -10]);
    }
}
