#[derive(Debug)]
enum Node {
    Num(Option<i128>),
    Neg(Box<Node>),
    Bin(u8, Box<Node>, Box<Node>),
}

#[derive(Clone, Copy, PartialEq, Debug)]
enum Tok {
    Num(usize, usize),
    Op(u8),
}

struct Parser<'a> {
    s: &'a [i64],
    toks: Vec<Tok>,
    pos: usize,
}

impl<'a> Parser<'a> {
    fn peek_op(&self) -> Option<u8> {
        match self.toks.get(self.pos) {
            Some(Tok::Op(c)) => Some(*c),
            _ => None,
        }
    }
    fn expr(&mut self) -> Result<Node, ()> {
        let mut t = self.term()?;
        while let Some(c) = self.peek_op() {
            if c == b'+' || c == b'-' {
                self.pos += 1;
                let r = self.term()?;
                t = Node::Bin(c, Box::new(t), Box::new(r));
            } else {
                break;
            }
        }
        Ok(t)
    }
    fn term(&mut self) -> Result<Node, ()> {
        let mut t = self.unary()?;
        while let Some(c) = self.peek_op() {
            if c == b'*' || c == b'/' || c == b'%' {
                self.pos += 1;
                let r = self.unary()?;
                t = Node::Bin(c, Box::new(t), Box::new(r));
            } else {
                break;
            }
        }
        Ok(t)
    }
    fn unary(&mut self) -> Result<Node, ()> {
        if self.peek_op() == Some(b'-') {
            self.pos += 1;
            let u = self.unary()?;
            return Ok(Node::Neg(Box::new(u)));
        }
        self.primary()
    }
    fn primary(&mut self) -> Result<Node, ()> {
        match self.toks.get(self.pos).copied() {
            Some(Tok::Num(a, b)) => {
                self.pos += 1;
                let mut v: i128 = 0;
                let mut ok = true;
                for &d in &self.s[a..b] {
                    v = v * 10 + (d - 48) as i128;
                    if v > i64::MAX as i128 {
                        ok = false;
                        break;
                    }
                }
                Ok(Node::Num(if ok { Some(v) } else { None }))
            }
            Some(Tok::Op(b'(')) => {
                self.pos += 1;
                let e = self.expr()?;
                if self.peek_op() == Some(b')') {
                    self.pos += 1;
                    Ok(e)
                } else {
                    Err(())
                }
            }
            _ => Err(()),
        }
    }
}

fn lim(v: i128) -> Result<i128, i64> {
    if v < i64::MIN as i128 || v > i64::MAX as i128 {
        Err(3)
    } else {
        Ok(v)
    }
}

fn ev(n: &Node) -> Result<i128, i64> {
    match n {
        Node::Num(None) => Err(3),
        Node::Num(Some(v)) => Ok(*v),
        Node::Neg(a) => {
            let x = ev(a)?;
            lim(-x)
        }
        Node::Bin(op, a, b) => {
            let x = ev(a)?;
            let y = ev(b)?;
            match *op {
                b'+' => lim(x + y),
                b'-' => lim(x - y),
                b'*' => lim(x * y),
                _ => {
                    if y == 0 {
                        return Err(2);
                    }
                    let mut q = x / y;
                    if x % y != 0 && ((x < 0) != (y < 0)) {
                        q -= 1;
                    }
                    if *op == b'/' {
                        lim(q)
                    } else {
                        lim(x - y * q)
                    }
                }
            }
        }
    }
}

pub fn eval_expr(s: &[i64]) -> Vec<i64> {
    let mut toks = Vec::new();
    let mut i = 0;
    while i < s.len() {
        let c = s[i];
        if c == 32 {
            i += 1;
        } else if (48..=57).contains(&c) {
            let st = i;
            while i < s.len() && (48..=57).contains(&s[i]) {
                i += 1;
            }
            toks.push(Tok::Num(st, i));
        } else if c == 43 || c == 45 || c == 42 || c == 47 || c == 37 || c == 40 || c == 41 {
            toks.push(Tok::Op(c as u8));
            i += 1;
        } else {
            return vec![1, 0];
        }
    }
    let mut p = Parser { s, toks, pos: 0 };
    let tree = match p.expr() {
        Ok(t) => t,
        Err(_) => return vec![1, 0],
    };
    if p.pos != p.toks.len() {
        return vec![1, 0];
    }
    match ev(&tree) {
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
        assert_eq!(e("-2*3"), vec![0, -6]);
        assert_eq!(e("7/-2"), vec![0, -4]);
        assert_eq!(e("7%-2"), vec![0, -1]);
        assert_eq!(e("-7/2"), vec![0, -4]);
        assert_eq!(e("-7%2"), vec![0, 1]);
        assert_eq!(e(""), vec![1, 0]);
        assert_eq!(e("   "), vec![1, 0]);
        assert_eq!(e("-9223372036854775808"), vec![3, 0]);
        assert_eq!(e("-9223372036854775807-1"), vec![0, i64::MIN]);
        assert_eq!(e("-(-9223372036854775807-1)"), vec![3, 0]);
        assert_eq!(e("(-9223372036854775807-1)/-1"), vec![3, 0]);
        assert_eq!(e("(-9223372036854775807-1)%-1"), vec![0, 0]);
        assert_eq!(e("1/0"), vec![2, 0]);
        assert_eq!(e("1%0"), vec![2, 0]);
        assert_eq!(e("1/0+("), vec![1, 0]);
        assert_eq!(e("(1/0)*99999999999999999999"), vec![2, 0]);
        assert_eq!(e("99999999999999999999*(1/0)"), vec![3, 0]);
        assert_eq!(e(" ( 1 + 2 ) * 3 "), vec![0, 9]);
        assert_eq!(e("1 2"), vec![1, 0]);
        assert_eq!(e("+1"), vec![1, 0]);
        assert_eq!(e("--5"), vec![0, 5]);
        assert_eq!(e("2 - - 3"), vec![0, 5]);
        assert_eq!(e("0000000000000000000000000005"), vec![0, 5]);
        assert_eq!(e("()"), vec![1, 0]);
        assert_eq!(e("1+"), vec![1, 0]);
        assert_eq!(e("a"), vec![1, 0]);
        assert_eq!(e("(1))"), vec![1, 0]);
        assert_eq!(e("9223372036854775807"), vec![0, i64::MAX]);
        assert_eq!(e("9223372036854775807+1"), vec![3, 0]);
        assert_eq!(e("2*3+4*5-6/4"), vec![0, 25]);
        assert_eq!(e("1 0"), vec![1, 0]);
        assert_eq!(e("5-"), vec![1, 0]);
    }
}
