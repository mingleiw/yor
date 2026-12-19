pub fn balanced(s: &[i64]) -> bool {
    let mut stack: Vec<i64> = Vec::new();
    for &c in s {
        match c {
            40 | 91 | 123 => stack.push(c),
            41 | 93 | 125 => {
                let open = match c {
                    41 => 40,
                    93 => 91,
                    _ => 123,
                };
                match stack.pop() {
                    Some(t) if t == open => {}
                    _ => return false,
                }
            }
            _ => {}
        }
    }
    stack.is_empty()
}

#[cfg(test)]
mod tests {
    use super::*;
    fn b(s: &str) -> bool {
        let v: Vec<i64> = s.bytes().map(|x| x as i64).collect();
        balanced(&v)
    }
    #[test]
    fn t() {
        assert!(b(""));
        assert!(b("abc"));
        assert!(b("([]{})"));
        assert!(b("a(b[c]{d}e)f"));
        assert!(!b("(]"));
        assert!(!b("([)]"));
        assert!(!b("("));
        assert!(!b(")"));
        assert!(!b("())("));
        assert!(b("<>"));
    }
}
