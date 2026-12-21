#[derive(Clone, Copy, PartialEq, Debug)]
enum Tok {
    Num(i128),
    Op(u8),
    LP,
    RP,
}

enum Node {
    Num(i128),
    Neg(Box<Node>),
    Bin(u8, Box<Node>, Box<Node>),
}

const LIM: i128 = 1i128 << 64;

fn tokenize(s: &[i64]) -> Option<Vec<Tok>> {
    let mut v = Vec::new();
    let mut i = 0;
    while i < s.len() {
        let c = s[i];
        if c == 32 {
            i += 1;
            continue;
        }
        if (48..=57).contains(&c) {
            let mut n: i128 = 0;
            while i < s.len() && (48..=57).contains(&s[i]) {
                n = n * 10 + (s[i] - 48) as i128;
                if n > LIM {
                    n = LIM;
                }
                i += 1;
            }
            v.push(Tok::Num(n));
            continue;
        }
        match c {
            43 | 45 | 42 | 47 | 37 => v.push(Tok::Op(c as u8)),
            40 => v.push(Tok::LP),
            41 => v.push(Tok::RP),
            _ => return None,
        }
        i += 1;
    }
    Some(v)
}

struct Parser<'a> {
    t: &'a [Tok],
    i: usize,
}

impl<'a> Parser<'a> {
    fn peek(&self) -> Option<Tok> {
        self.t.get(self.i).copied()
    }
    fn expr(&mut self) -> Option<Node> {
        let mut l = self.term()?;
        while let Some(Tok::Op(o)) = self.peek() {
            if o == b'+' || o == b'-' {
                self.i += 1;
                let r = self.term()?;
                l = Node::Bin(o, Box::new(l), Box::new(r));
            } else {
                break;
            }
        }
        Some(l)
    }
    fn term(&mut self) -> Option<Node> {
        let mut l = self.unary()?;
        while let Some(Tok::Op(o)) = self.peek() {
            if o == b'*' || o == b'/' || o == b'%' {
                self.i += 1;
                let r = self.unary()?;
                l = Node::Bin(o, Box::new(l), Box::new(r));
            } else {
                break;
            }
        }
        Some(l)
    }
    fn unary(&mut self) -> Option<Node> {
        if self.peek() == Some(Tok::Op(b'-')) {
            self.i += 1;
            let a = self.unary()?;
            return Some(Node::Neg(Box::new(a)));
        }
        self.primary()
    }
    fn primary(&mut self) -> Option<Node> {
        match self.peek()? {
            Tok::Num(v) => {
                self.i += 1;
                Some(Node::Num(v))
            }
            Tok::LP => {
                self.i += 1;
                let e = self.expr()?;
                if self.peek() == Some(Tok::RP) {
                    self.i += 1;
                    Some(e)
                } else {
                    None
                }
            }
            _ => None,
        }
    }
}

fn chk(v: i128) -> Result<i128, i64> {
    if v < i64::MIN as i128 || v > i64::MAX as i128 {
        Err(3)
    } else {
        Ok(v)
    }
}

fn ev(n: &Node) -> Result<i128, i64> {
    match n {
        Node::Num(v) => chk(*v),
        Node::Neg(a) => {
            let x = ev(a)?;
            chk(-x)
        }
        Node::Bin(op, a, b) => {
            let x = ev(a)?;
            let y = ev(b)?;
            match *op {
                b'+' => chk(x + y),
                b'-' => chk(x - y),
                b'*' => chk(x * y),
                _ => {
                    if y == 0 {
                        return Err(2);
                    }
                    let mut q = x / y;
                    if x % y != 0 && ((x < 0) != (y < 0)) {
                        q -= 1;
                    }
                    if *op == b'/' {
                        chk(q)
                    } else {
                        chk(x - y * q)
                    }
                }
            }
        }
    }
}

pub fn eval_expr(s: &[i64]) -> Vec<i64> {
    let toks = match tokenize(s) {
        Some(t) => t,
        None => return vec![1, 0],
    };
    if toks.is_empty() {
        return vec![1, 0];
    }
    let mut p = Parser { t: &toks, i: 0 };
    let node = match p.expr() {
        Some(n) if p.i == toks.len() => n,
        _ => return vec![1, 0],
    };
    match ev(&node) {
        Ok(v) => vec![0, v as i64],
        Err(c) => vec![c, 0],
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn e(s: &str) -> Vec<i64> {
        eval_expr(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    #[test]
    fn t() {
        assert_eq!(e("8-3-2"), vec![0, 3]);
        assert_eq!(e(" -2*3 "), vec![0, -6]);
        assert_eq!(e("7/-2"), vec![0, -4]);
        assert_eq!(e("7%-2"), vec![0, -1]);
        assert_eq!(e("-7%2"), vec![0, 1]);
        assert_eq!(e("-7/2"), vec![0, -4]);
        assert_eq!(e("6/3"), vec![0, 2]);
        assert_eq!(e(""), vec![1, 0]);
        assert_eq!(e("   "), vec![1, 0]);
        assert_eq!(e("1 2"), vec![1, 0]);
        assert_eq!(e("--1"), vec![0, 1]);
        assert_eq!(e("+1"), vec![1, 0]);
        assert_eq!(e("()"), vec![1, 0]);
        assert_eq!(e("(1"), vec![1, 0]);
        assert_eq!(e("1)"), vec![1, 0]);
        assert_eq!(e("1+"), vec![1, 0]);
        assert_eq!(e("1a"), vec![1, 0]);
        assert_eq!(e("1/0 +"), vec![1, 0]);
        assert_eq!(e("007"), vec![0, 7]);
        assert_eq!(e("1/0"), vec![2, 0]);
        assert_eq!(e("5%0"), vec![2, 0]);
        assert_eq!(e("(1/0)+99999999999999999999"), vec![2, 0]);
        assert_eq!(e("99999999999999999999+1/0"), vec![3, 0]);
        assert_eq!(e("-9223372036854775808"), vec![3, 0]);
        assert_eq!(e("9223372036854775807"), vec![0, i64::MAX]);
        assert_eq!(e("-9223372036854775807-1"), vec![0, i64::MIN]);
        assert_eq!(e("(-9223372036854775807-1)/-1"), vec![3, 0]);
        assert_eq!(e("(-9223372036854775807-1)%-1"), vec![0, 0]);
        assert_eq!(e("-(-9223372036854775807-1)"), vec![3, 0]);
        assert_eq!(e("9223372036854775807*2"), vec![3, 0]);
        assert_eq!(e("000000000000000000000000000000000000000001"), vec![0, 1]);
        assert_eq!(e("((((2))))*(3+4)"), vec![0, 14]);
        assert_eq!(e("2*-3"), vec![0, -6]);
        assert_eq!(e("1-(-2)"), vec![0, 3]);
    }
}
