#[derive(Clone, Copy, PartialEq, Debug)]
enum Tok {
    Num(usize), // index into literal table
    Or,
    And,
    Eq,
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
    Not,
    Quest,
    Colon,
    LParen,
    RParen,
}

enum Expr {
    // None means literal exceeds i64::MAX
    Lit(Option<i64>),
    Neg(Box<Expr>),
    Not(Box<Expr>),
    Bin(Tok, Box<Expr>, Box<Expr>),
    Cond(Box<Expr>, Box<Expr>, Box<Expr>),
}

fn lit_value(digits: &[u8]) -> Option<i64> {
    let mut v: i64 = 0;
    for &d in digits {
        v = v.checked_mul(10)?.checked_add((d - b'0') as i64)?;
    }
    Some(v)
}

fn tokenize(s: &[i64], lits: &mut Vec<Option<i64>>) -> Option<Vec<Tok>> {
    let n = s.len();
    let mut toks = Vec::new();
    let mut i = 0usize;
    let at = |j: usize| -> i64 { if j < n { s[j] } else { -1 } };
    while i < n {
        let c = s[i];
        if c == 32 {
            i += 1;
            continue;
        }
        if (48..=57).contains(&c) {
            let mut j = i;
            let mut digits = Vec::new();
            while j < n && (48..=57).contains(&s[j]) {
                digits.push(s[j] as u8);
                j += 1;
            }
            lits.push(lit_value(&digits));
            toks.push(Tok::Num(lits.len() - 1));
            i = j;
            continue;
        }
        let next = at(i + 1);
        let (t, w) = match c as u8 {
            b'|' if next == b'|' as i64 => (Tok::Or, 2),
            b'&' if next == b'&' as i64 => (Tok::And, 2),
            b'=' if next == b'=' as i64 => (Tok::Eq, 2),
            b'!' if next == b'=' as i64 => (Tok::Ne, 2),
            b'<' if next == b'=' as i64 => (Tok::Le, 2),
            b'>' if next == b'=' as i64 => (Tok::Ge, 2),
            b'<' => (Tok::Lt, 1),
            b'>' => (Tok::Gt, 1),
            b'+' => (Tok::Plus, 1),
            b'-' => (Tok::Minus, 1),
            b'*' => (Tok::Star, 1),
            b'/' => (Tok::Slash, 1),
            b'%' => (Tok::Percent, 1),
            b'!' => (Tok::Not, 1),
            b'?' => (Tok::Quest, 1),
            b':' => (Tok::Colon, 1),
            b'(' => (Tok::LParen, 1),
            b')' => (Tok::RParen, 1),
            _ => return None,
        };
        if !(0..=127).contains(&c) {
            return None;
        }
        toks.push(t);
        i += w;
    }
    Some(toks)
}

struct Parser<'a> {
    toks: &'a [Tok],
    pos: usize,
    lits: &'a [Option<i64>],
}

impl<'a> Parser<'a> {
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
    fn cond(&mut self) -> Option<Expr> {
        let c = self.or()?;
        if self.eat(Tok::Quest) {
            let x = self.cond()?;
            if !self.eat(Tok::Colon) {
                return None;
            }
            let y = self.cond()?;
            return Some(Expr::Cond(Box::new(c), Box::new(x), Box::new(y)));
        }
        Some(c)
    }
    fn or(&mut self) -> Option<Expr> {
        let mut l = self.and()?;
        while self.eat(Tok::Or) {
            let r = self.and()?;
            l = Expr::Bin(Tok::Or, Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn and(&mut self) -> Option<Expr> {
        let mut l = self.eq()?;
        while self.eat(Tok::And) {
            let r = self.eq()?;
            l = Expr::Bin(Tok::And, Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn eq(&mut self) -> Option<Expr> {
        let l = self.rel()?;
        match self.peek() {
            Some(t @ (Tok::Eq | Tok::Ne)) => {
                self.pos += 1;
                let r = self.rel()?;
                Some(Expr::Bin(t, Box::new(l), Box::new(r)))
            }
            _ => Some(l),
        }
    }
    fn rel(&mut self) -> Option<Expr> {
        let l = self.sum()?;
        match self.peek() {
            Some(t @ (Tok::Lt | Tok::Le | Tok::Gt | Tok::Ge)) => {
                self.pos += 1;
                let r = self.sum()?;
                Some(Expr::Bin(t, Box::new(l), Box::new(r)))
            }
            _ => Some(l),
        }
    }
    fn sum(&mut self) -> Option<Expr> {
        let mut l = self.product()?;
        while let Some(t @ (Tok::Plus | Tok::Minus)) = self.peek() {
            self.pos += 1;
            let r = self.product()?;
            l = Expr::Bin(t, Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn product(&mut self) -> Option<Expr> {
        let mut l = self.unary()?;
        while let Some(t @ (Tok::Star | Tok::Slash | Tok::Percent)) = self.peek() {
            self.pos += 1;
            let r = self.unary()?;
            l = Expr::Bin(t, Box::new(l), Box::new(r));
        }
        Some(l)
    }
    fn unary(&mut self) -> Option<Expr> {
        if self.eat(Tok::Not) {
            return Some(Expr::Not(Box::new(self.unary()?)));
        }
        if self.eat(Tok::Minus) {
            return Some(Expr::Neg(Box::new(self.unary()?)));
        }
        self.primary()
    }
    fn primary(&mut self) -> Option<Expr> {
        match self.peek() {
            Some(Tok::Num(k)) => {
                self.pos += 1;
                Some(Expr::Lit(self.lits[k]))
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

fn eval(e: &Expr) -> Result<i64, i64> {
    match e {
        Expr::Lit(v) => v.ok_or(3),
        Expr::Neg(x) => eval(x)?.checked_neg().ok_or(3),
        Expr::Not(x) => Ok(if eval(x)? == 0 { 1 } else { 0 }),
        Expr::Cond(c, x, y) => {
            if eval(c)? != 0 {
                eval(x)
            } else {
                eval(y)
            }
        }
        Expr::Bin(op, l, r) => match op {
            Tok::And => {
                if eval(l)? == 0 {
                    Ok(0)
                } else {
                    Ok((eval(r)? != 0) as i64)
                }
            }
            Tok::Or => {
                if eval(l)? != 0 {
                    Ok(1)
                } else {
                    Ok((eval(r)? != 0) as i64)
                }
            }
            _ => {
                let a = eval(l)?;
                let b = eval(r)?;
                match op {
                    Tok::Eq => Ok((a == b) as i64),
                    Tok::Ne => Ok((a != b) as i64),
                    Tok::Lt => Ok((a < b) as i64),
                    Tok::Le => Ok((a <= b) as i64),
                    Tok::Gt => Ok((a > b) as i64),
                    Tok::Ge => Ok((a >= b) as i64),
                    Tok::Plus => a.checked_add(b).ok_or(3),
                    Tok::Minus => a.checked_sub(b).ok_or(3),
                    Tok::Star => a.checked_mul(b).ok_or(3),
                    Tok::Slash => {
                        if b == 0 {
                            Err(2)
                        } else {
                            a.checked_div(b).ok_or(3)
                        }
                    }
                    Tok::Percent => {
                        if b == 0 {
                            Err(2)
                        } else {
                            a.checked_rem(b).ok_or(3)
                        }
                    }
                    _ => unreachable!(),
                }
            }
        },
    }
}

pub fn eval_logic(s: &[i64]) -> Vec<i64> {
    let mut lits = Vec::new();
    let toks = match tokenize(s, &mut lits) {
        Some(t) => t,
        None => return vec![1, 0],
    };
    let mut p = Parser { toks: &toks, pos: 0, lits: &lits };
    let e = match p.cond() {
        Some(e) if p.pos == toks.len() => e,
        _ => return vec![1, 0],
    };
    match eval(&e) {
        Ok(v) => vec![0, v],
        Err(c) => vec![c, 0],
    }
}
