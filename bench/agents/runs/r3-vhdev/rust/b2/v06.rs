#[derive(Clone, Copy, PartialEq, Debug)]
enum Tok {
    Num(Option<i64>),
    OrOr,
    AndAnd,
    EqEq,
    Ne,
    Lt,
    Le,
    Gt,
    Ge,
    Plus,
    Minus,
    Star,
    Slash,
    Percent,
    Bang,
    Quest,
    Colon,
    LParen,
    RParen,
}

enum Node {
    Num(Option<i64>),
    Neg(Box<Node>),
    Not(Box<Node>),
    Bin(Tok, Box<Node>, Box<Node>),
    And(Box<Node>, Box<Node>),
    Or(Box<Node>, Box<Node>),
    Cond(Box<Node>, Box<Node>, Box<Node>),
}

fn lex(s: &[i64]) -> Option<Vec<Tok>> {
    let mut toks = Vec::new();
    let n = s.len();
    let mut i = 0usize;
    let at = |k: usize| -> i64 { if k < n { s[k] } else { -1 } };
    while i < n {
        let c = s[i];
        if c == 32 {
            i += 1;
            continue;
        }
        if (48..=57).contains(&c) {
            let mut v: Option<i64> = Some(0);
            while i < n && (48..=57).contains(&s[i]) {
                let d = s[i] - 48;
                v = v.and_then(|x| x.checked_mul(10)).and_then(|x| x.checked_add(d));
                i += 1;
            }
            toks.push(Tok::Num(v));
            continue;
        }
        let next = at(i + 1);
        let (t, len) = match c {
            124 => {
                if next == 124 {
                    (Tok::OrOr, 2)
                } else {
                    return None;
                }
            }
            38 => {
                if next == 38 {
                    (Tok::AndAnd, 2)
                } else {
                    return None;
                }
            }
            61 => {
                if next == 61 {
                    (Tok::EqEq, 2)
                } else {
                    return None;
                }
            }
            33 => {
                if next == 61 {
                    (Tok::Ne, 2)
                } else {
                    (Tok::Bang, 1)
                }
            }
            60 => {
                if next == 61 {
                    (Tok::Le, 2)
                } else {
                    (Tok::Lt, 1)
                }
            }
            62 => {
                if next == 61 {
                    (Tok::Ge, 2)
                } else {
                    (Tok::Gt, 1)
                }
            }
            43 => (Tok::Plus, 1),
            45 => (Tok::Minus, 1),
            42 => (Tok::Star, 1),
            47 => (Tok::Slash, 1),
            37 => (Tok::Percent, 1),
            63 => (Tok::Quest, 1),
            58 => (Tok::Colon, 1),
            40 => (Tok::LParen, 1),
            41 => (Tok::RParen, 1),
            _ => return None,
        };
        toks.push(t);
        i += len;
    }
    Some(toks)
}

struct Parser {
    toks: Vec<Tok>,
    pos: usize,
}

impl Parser {
    fn peek(&self) -> Option<Tok> {
        self.toks.get(self.pos).copied()
    }
    fn eat(&mut self, t: Tok) -> bool {
        if self.peek() == Some(t) {
            self.pos += 1;
            true
        } else {
            false
        }
    }
    fn cond(&mut self) -> Option<Node> {
        let c = self.or()?;
        if self.eat(Tok::Quest) {
            let x = self.cond()?;
            if !self.eat(Tok::Colon) {
                return None;
            }
            let y = self.cond()?;
            return Some(Node::Cond(Box::new(c), Box::new(x), Box::new(y)));
        }
        Some(c)
    }
    fn or(&mut self) -> Option<Node> {
        let mut l = self.and()?;
        while self.eat(Tok::OrOr) {
            let r = self.and()?;
            l = Node::Or(Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn and(&mut self) -> Option<Node> {
        let mut l = self.eq()?;
        while self.eat(Tok::AndAnd) {
            let r = self.eq()?;
            l = Node::And(Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn eq(&mut self) -> Option<Node> {
        let l = self.rel()?;
        match self.peek() {
            Some(t @ (Tok::EqEq | Tok::Ne)) => {
                self.pos += 1;
                let r = self.rel()?;
                Some(Node::Bin(t, Box::new(l), Box::new(r)))
            }
            _ => Some(l),
        }
    }
    fn rel(&mut self) -> Option<Node> {
        let l = self.sum()?;
        match self.peek() {
            Some(t @ (Tok::Lt | Tok::Le | Tok::Gt | Tok::Ge)) => {
                self.pos += 1;
                let r = self.sum()?;
                Some(Node::Bin(t, Box::new(l), Box::new(r)))
            }
            _ => Some(l),
        }
    }
    fn sum(&mut self) -> Option<Node> {
        let mut l = self.product()?;
        while let Some(t @ (Tok::Plus | Tok::Minus)) = self.peek() {
            self.pos += 1;
            let r = self.product()?;
            l = Node::Bin(t, Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn product(&mut self) -> Option<Node> {
        let mut l = self.unary()?;
        while let Some(t @ (Tok::Star | Tok::Slash | Tok::Percent)) = self.peek() {
            self.pos += 1;
            let r = self.unary()?;
            l = Node::Bin(t, Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn unary(&mut self) -> Option<Node> {
        if self.eat(Tok::Bang) {
            return Some(Node::Not(Box::new(self.unary()?)));
        }
        if self.eat(Tok::Minus) {
            return Some(Node::Neg(Box::new(self.unary()?)));
        }
        self.primary()
    }
    fn primary(&mut self) -> Option<Node> {
        match self.peek() {
            Some(Tok::Num(v)) => {
                self.pos += 1;
                Some(Node::Num(v))
            }
            Some(Tok::LParen) => {
                self.pos += 1;
                let e = self.cond()?;
                if !self.eat(Tok::RParen) {
                    return None;
                }
                Some(e)
            }
            _ => None,
        }
    }
}

fn eval(n: &Node) -> Result<i64, i64> {
    match n {
        Node::Num(v) => v.ok_or(3),
        Node::Neg(a) => {
            let x = eval(a)?;
            x.checked_neg().ok_or(3)
        }
        Node::Not(a) => {
            let x = eval(a)?;
            Ok((x == 0) as i64)
        }
        Node::And(a, b) => {
            if eval(a)? == 0 {
                Ok(0)
            } else {
                Ok((eval(b)? != 0) as i64)
            }
        }
        Node::Or(a, b) => {
            if eval(a)? != 0 {
                Ok(1)
            } else {
                Ok((eval(b)? != 0) as i64)
            }
        }
        Node::Cond(c, x, y) => {
            if eval(c)? != 0 {
                eval(x)
            } else {
                eval(y)
            }
        }
        Node::Bin(op, a, b) => {
            let x = eval(a)?;
            let y = eval(b)?;
            match op {
                Tok::EqEq => Ok((x == y) as i64),
                Tok::Ne => Ok((x != y) as i64),
                Tok::Lt => Ok((x < y) as i64),
                Tok::Le => Ok((x <= y) as i64),
                Tok::Gt => Ok((x > y) as i64),
                Tok::Ge => Ok((x >= y) as i64),
                Tok::Plus => x.checked_add(y).ok_or(3),
                Tok::Minus => x.checked_sub(y).ok_or(3),
                Tok::Star => x.checked_mul(y).ok_or(3),
                Tok::Slash => {
                    if y == 0 {
                        Err(2)
                    } else {
                        x.checked_div(y).ok_or(3)
                    }
                }
                Tok::Percent => {
                    if y == 0 {
                        Err(2)
                    } else {
                        x.checked_rem(y).ok_or(3)
                    }
                }
                _ => Err(1),
            }
        }
    }
}

pub fn eval_logic(s: &[i64]) -> Vec<i64> {
    let toks = match lex(s) {
        Some(t) => t,
        None => return vec![1, 0],
    };
    let mut p = Parser { toks, pos: 0 };
    let tree = match p.cond() {
        Some(t) if p.pos == p.toks.len() => t,
        _ => return vec![1, 0],
    };
    match eval(&tree) {
        Ok(v) => vec![0, v],
        Err(c) => vec![c, 0],
    }
}
