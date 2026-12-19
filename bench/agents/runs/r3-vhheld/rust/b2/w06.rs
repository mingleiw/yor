#[derive(Clone, Copy, PartialEq, Debug)]
enum Tok {
    Num(Option<i64>),
    Name(usize),
    Pow,
    Shl,
    Shr,
    Plus,
    Minus,
    Star,
    Slash,
    Percent,
    Amp,
    Pipe,
    Caret,
    Tilde,
    Assign,
    Semi,
    LParen,
    RParen,
}

enum Expr {
    Num(Option<i64>),
    Var(usize),
    Neg(Box<Expr>),
    Not(Box<Expr>),
    Bin(Tok, Box<Expr>, Box<Expr>),
}

enum Stmt {
    Assign(usize, Expr),
    Expr(Expr),
}

fn tokenize(s: &[i64]) -> Option<Vec<Tok>> {
    let mut toks = Vec::new();
    let n = s.len();
    let mut i = 0;
    let ch = |i: usize| -> i64 { if i < n { s[i] } else { -1 } };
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
        if (97..=122).contains(&c) {
            toks.push(Tok::Name((c - 97) as usize));
            i += 1;
            continue;
        }
        let c2 = ch(i + 1);
        let (t, len) = match c {
            42 if c2 == 42 => (Tok::Pow, 2),
            60 if c2 == 60 => (Tok::Shl, 2),
            62 if c2 == 62 => (Tok::Shr, 2),
            43 => (Tok::Plus, 1),
            45 => (Tok::Minus, 1),
            42 => (Tok::Star, 1),
            47 => (Tok::Slash, 1),
            37 => (Tok::Percent, 1),
            38 => (Tok::Amp, 1),
            124 => (Tok::Pipe, 1),
            94 => (Tok::Caret, 1),
            126 => (Tok::Tilde, 1),
            61 => (Tok::Assign, 1),
            59 => (Tok::Semi, 1),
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
    fn peek2(&self) -> Option<Tok> {
        self.toks.get(self.pos + 1).copied()
    }
    fn program(&mut self) -> Option<Vec<Stmt>> {
        let mut stmts = vec![self.stmt()?];
        while self.peek() == Some(Tok::Semi) {
            self.pos += 1;
            stmts.push(self.stmt()?);
        }
        if self.pos != self.toks.len() {
            return None;
        }
        Some(stmts)
    }
    fn stmt(&mut self) -> Option<Stmt> {
        if let (Some(Tok::Name(v)), Some(Tok::Assign)) = (self.peek(), self.peek2()) {
            self.pos += 2;
            let e = self.expr()?;
            return Some(Stmt::Assign(v, e));
        }
        Some(Stmt::Expr(self.expr()?))
    }
    fn binlevel(&mut self, ops: &[Tok], next: fn(&mut Parser) -> Option<Expr>) -> Option<Expr> {
        let mut left = next(self)?;
        while let Some(t) = self.peek() {
            if ops.contains(&t) {
                self.pos += 1;
                let right = next(self)?;
                left = Expr::Bin(t, Box::new(left), Box::new(right));
            } else {
                break;
            }
        }
        Some(left)
    }
    fn expr(&mut self) -> Option<Expr> {
        self.binlevel(&[Tok::Pipe], Parser::xor)
    }
    fn xor(&mut self) -> Option<Expr> {
        self.binlevel(&[Tok::Caret], Parser::and)
    }
    fn and(&mut self) -> Option<Expr> {
        self.binlevel(&[Tok::Amp], Parser::shift)
    }
    fn shift(&mut self) -> Option<Expr> {
        self.binlevel(&[Tok::Shl, Tok::Shr], Parser::sum)
    }
    fn sum(&mut self) -> Option<Expr> {
        self.binlevel(&[Tok::Plus, Tok::Minus], Parser::product)
    }
    fn product(&mut self) -> Option<Expr> {
        self.binlevel(&[Tok::Star, Tok::Slash, Tok::Percent], Parser::unary)
    }
    fn unary(&mut self) -> Option<Expr> {
        match self.peek() {
            Some(Tok::Minus) => {
                self.pos += 1;
                Some(Expr::Neg(Box::new(self.unary()?)))
            }
            Some(Tok::Tilde) => {
                self.pos += 1;
                Some(Expr::Not(Box::new(self.unary()?)))
            }
            _ => self.power(),
        }
    }
    fn power(&mut self) -> Option<Expr> {
        let base = self.primary()?;
        if self.peek() == Some(Tok::Pow) {
            self.pos += 1;
            let e = self.unary()?;
            return Some(Expr::Bin(Tok::Pow, Box::new(base), Box::new(e)));
        }
        Some(base)
    }
    fn primary(&mut self) -> Option<Expr> {
        match self.peek()? {
            Tok::Num(v) => {
                self.pos += 1;
                Some(Expr::Num(v))
            }
            Tok::Name(v) => {
                self.pos += 1;
                Some(Expr::Var(v))
            }
            Tok::LParen => {
                self.pos += 1;
                let e = self.expr()?;
                if self.peek() != Some(Tok::RParen) {
                    return None;
                }
                self.pos += 1;
                Some(e)
            }
            _ => None,
        }
    }
}

fn fit(x: i128) -> Result<i64, i64> {
    if x < i64::MIN as i128 || x > i64::MAX as i128 {
        Err(3)
    } else {
        Ok(x as i64)
    }
}

fn eval(e: &Expr, vars: &[Option<i64>; 26]) -> Result<i64, i64> {
    match e {
        Expr::Num(v) => v.ok_or(3),
        Expr::Var(i) => vars[*i].ok_or(6),
        Expr::Neg(x) => fit(-(eval(x, vars)? as i128)),
        Expr::Not(x) => Ok(!eval(x, vars)?),
        Expr::Bin(op, l, r) => {
            let a = eval(l, vars)?;
            let b = eval(r, vars)?;
            let (a1, b1) = (a as i128, b as i128);
            match op {
                Tok::Plus => fit(a1 + b1),
                Tok::Minus => fit(a1 - b1),
                Tok::Star => fit(a1 * b1),
                Tok::Slash => {
                    if b == 0 {
                        return Err(2);
                    }
                    fit(a1.div_euclid(b1))
                }
                Tok::Percent => {
                    if b == 0 {
                        return Err(2);
                    }
                    fit(a1.rem_euclid(b1))
                }
                Tok::Amp => Ok(a & b),
                Tok::Pipe => Ok(a | b),
                Tok::Caret => Ok(a ^ b),
                Tok::Shl => {
                    if !(0..=63).contains(&b) {
                        return Err(5);
                    }
                    fit(a1 * (1i128 << b))
                }
                Tok::Shr => {
                    if !(0..=63).contains(&b) {
                        return Err(5);
                    }
                    Ok(a >> b)
                }
                Tok::Pow => {
                    if b < 0 {
                        return Err(4);
                    }
                    if b == 0 {
                        return Ok(1);
                    }
                    match a {
                        0 => return Ok(0),
                        1 => return Ok(1),
                        -1 => return Ok(if b % 2 == 0 { 1 } else { -1 }),
                        _ => {}
                    }
                    let limit: i128 = 1i128 << 63;
                    let mut acc: i128 = 1;
                    let mut k = 0i64;
                    while k < b {
                        acc *= a1;
                        if acc.abs() > limit {
                            return Err(3);
                        }
                        k += 1;
                    }
                    fit(acc)
                }
                _ => Err(1),
            }
        }
    }
}

pub fn calc_program(s: &[i64]) -> Vec<i64> {
    let toks = match tokenize(s) {
        Some(t) => t,
        None => return vec![1, 0],
    };
    let mut p = Parser { toks, pos: 0 };
    let stmts = match p.program() {
        Some(st) => st,
        None => return vec![1, 0],
    };
    let mut vars: [Option<i64>; 26] = [None; 26];
    let mut last = 0i64;
    for st in &stmts {
        let r = match st {
            Stmt::Assign(v, e) => eval(e, &vars).map(|x| {
                vars[*v] = Some(x);
                x
            }),
            Stmt::Expr(e) => eval(e, &vars),
        };
        match r {
            Ok(x) => last = x,
            Err(c) => return vec![c, 0],
        }
    }
    vec![0, last]
}

#[cfg(test)]
mod tests {
    use super::*;
    fn c(s: &str) -> Vec<i64> {
        calc_program(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    #[test]
    fn t() {
        assert_eq!(c(""), vec![1, 0]);
        assert_eq!(c("  "), vec![1, 0]);
        assert_eq!(c("1;"), vec![1, 0]);
        assert_eq!(c("2 ** 3 ** 2"), vec![0, 512]);
        assert_eq!(c("-2 ** 2"), vec![0, -4]);
        assert_eq!(c("2 ** -1"), vec![4, 0]);
        assert_eq!(c("7/-2"), vec![0, -3]);
        assert_eq!(c("7%-2"), vec![0, 1]);
        assert_eq!(c("-7/2"), vec![0, -4]);
        assert_eq!(c("-7%2"), vec![0, 1]);
        assert_eq!(c("-7/-2"), vec![0, 4]);
        assert_eq!(c("-7%-2"), vec![0, 1]);
        assert_eq!(c("a = b = 1"), vec![1, 0]);
        assert_eq!(c("a = 3; b = a * 2; b + a"), vec![0, 9]);
        assert_eq!(c("a + 1"), vec![6, 0]);
        assert_eq!(c("a = a + 1"), vec![6, 0]);
        assert_eq!(c("(-2) ** 63"), vec![0, i64::MIN]);
        assert_eq!(c("2 ** 63"), vec![3, 0]);
        assert_eq!(c("0 ** 0"), vec![0, 1]);
        assert_eq!(c("3 ** 999999999999"), vec![3, 0]);
        assert_eq!(c("9223372036854775807"), vec![0, i64::MAX]);
        assert_eq!(c("9223372036854775808"), vec![3, 0]);
        assert_eq!(c("-9223372036854775807 - 1"), vec![0, i64::MIN]);
        assert_eq!(c("x = -9223372036854775807 - 1; x / -1"), vec![3, 0]);
        assert_eq!(c("x = -9223372036854775807 - 1; x % -1"), vec![0, 0]);
        assert_eq!(c("1/0"), vec![2, 0]);
        assert_eq!(c("1 << 64"), vec![5, 0]);
        assert_eq!(c("1 << 63"), vec![3, 0]);
        assert_eq!(c("-1 << 63"), vec![0, i64::MIN]);
        assert_eq!(c("-7 >> 1"), vec![0, -4]);
        assert_eq!(c("~5"), vec![0, -6]);
        assert_eq!(c("6 & 3 | 8 ^ 1"), vec![0, 11]);
        assert_eq!(c("ab"), vec![1, 0]);
        assert_eq!(c("1 +"), vec![1, 0]);
        assert_eq!(c("2***3"), vec![1, 0]);
        assert_eq!(c("1/0; 1 +"), vec![1, 0]);
        assert_eq!(c("1/0 + a"), vec![2, 0]);
        assert_eq!(c("a + 1/0"), vec![6, 0]);
        assert_eq!(c("007"), vec![0, 7]);
        assert_eq!(c("(1"), vec![1, 0]);
        assert_eq!(c("1 < 2"), vec![1, 0]);
        assert_eq!(c("--3"), vec![0, 3]);
        assert_eq!(c("2 ** ~0"), vec![4, 0]);
        assert_eq!(c("2 ** 2 ** -1"), vec![4, 0]);
        assert_eq!(c("1 << -1"), vec![5, 0]);
        assert_eq!(c("a=1"), vec![0, 1]);
        assert_eq!(c("(a)=1"), vec![1, 0]);
        assert_eq!(c("1 2"), vec![1, 0]);
    }
}
