enum Node {
    Num(Option<i64>), // None => literal out of i64 range
    Neg(Box<Node>),
    Bin(u8, Box<Node>, Box<Node>),
}

struct Parser<'a> {
    s: &'a [i64],
    pos: usize,
}

impl<'a> Parser<'a> {
    fn skip_ws(&mut self) {
        while self.pos < self.s.len() && self.s[self.pos] == 32 {
            self.pos += 1;
        }
    }
    fn peek(&mut self) -> Option<i64> {
        self.skip_ws();
        self.s.get(self.pos).copied()
    }
    fn expr(&mut self) -> Option<Node> {
        let mut left = self.term()?;
        loop {
            match self.peek() {
                Some(c) if c == b'+' as i64 || c == b'-' as i64 => {
                    self.pos += 1;
                    let right = self.term()?;
                    left = Node::Bin(c as u8, Box::new(left), Box::new(right));
                }
                _ => return Some(left),
            }
        }
    }
    fn term(&mut self) -> Option<Node> {
        let mut left = self.unary()?;
        loop {
            match self.peek() {
                Some(c) if c == b'*' as i64 || c == b'/' as i64 || c == b'%' as i64 => {
                    self.pos += 1;
                    let right = self.unary()?;
                    left = Node::Bin(c as u8, Box::new(left), Box::new(right));
                }
                _ => return Some(left),
            }
        }
    }
    fn unary(&mut self) -> Option<Node> {
        match self.peek() {
            Some(c) if c == b'-' as i64 => {
                self.pos += 1;
                let inner = self.unary()?;
                Some(Node::Neg(Box::new(inner)))
            }
            _ => self.primary(),
        }
    }
    fn primary(&mut self) -> Option<Node> {
        match self.peek() {
            Some(c) if c == b'(' as i64 => {
                self.pos += 1;
                let e = self.expr()?;
                if self.peek() == Some(b')' as i64) {
                    self.pos += 1;
                    Some(e)
                } else {
                    None
                }
            }
            Some(c) if (b'0' as i64..=b'9' as i64).contains(&c) => {
                let mut v: Option<i64> = Some(0);
                while self.pos < self.s.len()
                    && (b'0' as i64..=b'9' as i64).contains(&self.s[self.pos])
                {
                    let d = self.s[self.pos] - b'0' as i64;
                    v = v.and_then(|x| x.checked_mul(10)).and_then(|x| x.checked_add(d));
                    self.pos += 1;
                }
                Some(Node::Num(v))
            }
            _ => None,
        }
    }
}

fn fit(v: i128) -> Result<i64, i64> {
    if v < i64::MIN as i128 || v > i64::MAX as i128 {
        Err(3)
    } else {
        Ok(v as i64)
    }
}

fn eval(n: &Node) -> Result<i64, i64> {
    match n {
        Node::Num(v) => v.ok_or(3),
        Node::Neg(x) => {
            let a = eval(x)?;
            fit(-(a as i128))
        }
        Node::Bin(op, l, r) => {
            let a = eval(l)? as i128;
            let b = eval(r)? as i128;
            match op {
                b'+' => fit(a + b),
                b'-' => fit(a - b),
                b'*' => fit(a * b),
                b'/' | b'%' => {
                    if b == 0 {
                        return Err(2);
                    }
                    let mut q = a / b;
                    if (a % b != 0) && ((a < 0) != (b < 0)) {
                        q -= 1;
                    }
                    if *op == b'/' {
                        fit(q)
                    } else {
                        fit(a - b * q)
                    }
                }
                _ => unreachable!(),
            }
        }
    }
}

pub fn eval_expr(s: &[i64]) -> Vec<i64> {
    let mut p = Parser { s, pos: 0 };
    let tree = match p.expr() {
        Some(t) => t,
        None => return vec![1, 0],
    };
    p.skip_ws();
    if p.pos != s.len() {
        return vec![1, 0];
    }
    match eval(&tree) {
        Ok(v) => vec![0, v],
        Err(c) => vec![c, 0],
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn e(s: &str) -> Vec<i64> { eval_expr(&s.bytes().map(|x| x as i64).collect::<Vec<_>>()) }
    #[test]
    fn t() {
        assert_eq!(e(""), vec![1, 0]);
        assert_eq!(e("   "), vec![1, 0]);
        assert_eq!(e("8-3-2"), vec![0, 3]);
        assert_eq!(e("-2*3"), vec![0, -6]);
        assert_eq!(e(" 2 + 3 * 4 "), vec![0, 14]);
        assert_eq!(e("7 / -2"), vec![0, -4]);
        assert_eq!(e("7 % -2"), vec![0, -1]);
        assert_eq!(e("-7 % 2"), vec![0, 1]);
        assert_eq!(e("-7 / 2"), vec![0, -4]);
        assert_eq!(e("6/-3"), vec![0, -2]);
        assert_eq!(e("1 2"), vec![1, 0]);
        assert_eq!(e("+1"), vec![1, 0]);
        assert_eq!(e("--1"), vec![0, 1]);
        assert_eq!(e("- - 1"), vec![0, 1]);
        assert_eq!(e("(1"), vec![1, 0]);
        assert_eq!(e("1)"), vec![1, 0]);
        assert_eq!(e("()"), vec![1, 0]);
        assert_eq!(e("1/0"), vec![2, 0]);
        assert_eq!(e("1%0"), vec![2, 0]);
        assert_eq!(e("1/0 +"), vec![1, 0]);
        assert_eq!(e("1/0 a"), vec![1, 0]);
        assert_eq!(e("-9223372036854775808"), vec![3, 0]);
        assert_eq!(e("-9223372036854775807-1"), vec![0, i64::MIN]);
        assert_eq!(e("9223372036854775807"), vec![0, i64::MAX]);
        assert_eq!(e("000000000000000000000000009223372036854775807"), vec![0, i64::MAX]);
        assert_eq!(e("9223372036854775808"), vec![3, 0]);
        assert_eq!(e("(-9223372036854775807-1)/-1"), vec![3, 0]);
        assert_eq!(e("(-9223372036854775807-1)%-1"), vec![0, 0]);
        assert_eq!(e("-(-9223372036854775807-1)"), vec![3, 0]);
        assert_eq!(e("1/0 + 99999999999999999999"), vec![2, 0]);
        assert_eq!(e("99999999999999999999 + 1/0"), vec![3, 0]);
        assert_eq!(e("1 0"), vec![1, 0]);
        assert_eq!(e("2*(3+4)%5"), vec![0, 4]);
        assert_eq!(e("1--1"), vec![0, 2]);
        assert_eq!(e("1-"), vec![1, 0]);
        assert_eq!(e("*1"), vec![1, 0]);
        assert_eq!(e("1\t+1"), vec![1, 0]);
        assert_eq!(e("4611686018427387904*2"), vec![3, 0]);
        assert_eq!(e("-4611686018427387904*2"), vec![0, i64::MIN]);
    }
}
