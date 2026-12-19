use std::collections::HashMap;

#[derive(Clone, PartialEq, Debug)]
enum Tok {
    Num(i64),
    Name(String),
    Kw(&'static str),
    Sym(&'static str),
    Invalid,
    Eof,
}

fn tokenize(s: &[u8]) -> Vec<(Tok, usize)> {
    let mut out = Vec::new();
    let n = s.len();
    let mut i = 0;
    while i < n {
        let c = s[i];
        if c == b' ' || c == b'\n' {
            i += 1;
            continue;
        }
        let start = i;
        if c.is_ascii_digit() {
            let mut v: u64 = 0;
            let mut big = false;
            while i < n && s[i].is_ascii_digit() {
                if !big {
                    v = v * 10 + (s[i] - b'0') as u64;
                    if v > 1_000_000_000_000 {
                        big = true;
                    }
                }
                i += 1;
            }
            if big {
                out.push((Tok::Invalid, start));
                return out;
            }
            out.push((Tok::Num(v as i64), start));
            continue;
        }
        if c.is_ascii_lowercase() {
            while i < n && (s[i].is_ascii_lowercase() || s[i].is_ascii_digit()) {
                i += 1;
            }
            let w = String::from_utf8(s[start..i].to_vec()).unwrap();
            let t = match w.as_str() {
                "if" => Tok::Kw("if"),
                "else" => Tok::Kw("else"),
                "while" => Tok::Kw("while"),
                "print" => Tok::Kw("print"),
                "break" => Tok::Kw("break"),
                _ => Tok::Name(w),
            };
            out.push((t, start));
            continue;
        }
        let two: Option<&'static str> = if i + 1 < n {
            match (c, s[i + 1]) {
                (b'=', b'=') => Some("=="),
                (b'!', b'=') => Some("!="),
                (b'<', b'=') => Some("<="),
                (b'>', b'=') => Some(">="),
                (b'&', b'&') => Some("&&"),
                (b'|', b'|') => Some("||"),
                _ => None,
            }
        } else {
            None
        };
        if let Some(t) = two {
            out.push((Tok::Sym(t), start));
            i += 2;
            continue;
        }
        let one: &'static str = match c {
            b'=' => "=",
            b'<' => "<",
            b'>' => ">",
            b'+' => "+",
            b'-' => "-",
            b'*' => "*",
            b'/' => "/",
            b'%' => "%",
            b'!' => "!",
            b'(' => "(",
            b')' => ")",
            b'{' => "{",
            b'}' => "}",
            b';' => ";",
            _ => {
                out.push((Tok::Invalid, start));
                return out;
            }
        };
        out.push((Tok::Sym(one), start));
        i += 1;
    }
    out.push((Tok::Eof, n));
    out
}

enum Expr {
    Num(i64),
    Var(String),
    Neg(Box<Expr>),
    Not(Box<Expr>),
    Bin(&'static str, Box<Expr>, Box<Expr>),
}

enum Stmt {
    Assign(String, Expr),
    Print(Expr),
    If(Expr, Vec<Stmt>, Option<Vec<Stmt>>),
    While(Expr, Vec<Stmt>),
    Break,
}

const LEVELS: [&[&str]; 6] = [
    &["||"],
    &["&&"],
    &["==", "!="],
    &["<", "<=", ">", ">="],
    &["+", "-"],
    &["*", "/", "%"],
];

struct Parser {
    toks: Vec<(Tok, usize)>,
    i: usize,
}

impl Parser {
    fn peek(&self) -> &Tok {
        &self.toks[self.i].0
    }
    fn pos(&self) -> usize {
        self.toks[self.i].1
    }
    fn advance(&mut self) {
        if self.i + 1 < self.toks.len() {
            self.i += 1;
        }
    }
    fn is_sym(&self, s: &str) -> bool {
        matches!(self.peek(), Tok::Sym(x) if *x == s)
    }
    fn expect(&mut self, s: &str) -> Result<(), usize> {
        if self.is_sym(s) {
            self.advance();
            Ok(())
        } else {
            Err(self.pos())
        }
    }
    fn program(&mut self) -> Result<Vec<Stmt>, usize> {
        let mut v = Vec::new();
        while *self.peek() != Tok::Eof {
            v.push(self.stmt(0)?);
        }
        Ok(v)
    }
    fn block(&mut self, d: usize) -> Result<Vec<Stmt>, usize> {
        self.expect("{")?;
        let mut v = Vec::new();
        while !self.is_sym("}") {
            v.push(self.stmt(d)?);
        }
        self.advance();
        Ok(v)
    }
    fn stmt(&mut self, d: usize) -> Result<Stmt, usize> {
        match self.peek().clone() {
            Tok::Name(n) => {
                self.advance();
                self.expect("=")?;
                let e = self.expr(0)?;
                self.expect(";")?;
                Ok(Stmt::Assign(n, e))
            }
            Tok::Kw("print") => {
                self.advance();
                let e = self.expr(0)?;
                self.expect(";")?;
                Ok(Stmt::Print(e))
            }
            Tok::Kw("if") => {
                self.advance();
                let e = self.expr(0)?;
                let b = self.block(d)?;
                let mut eb = None;
                if *self.peek() == Tok::Kw("else") {
                    self.advance();
                    eb = Some(self.block(d)?);
                }
                Ok(Stmt::If(e, b, eb))
            }
            Tok::Kw("while") => {
                self.advance();
                let e = self.expr(0)?;
                let b = self.block(d + 1)?;
                Ok(Stmt::While(e, b))
            }
            Tok::Kw("break") => {
                if d == 0 {
                    return Err(self.pos());
                }
                self.advance();
                self.expect(";")?;
                Ok(Stmt::Break)
            }
            _ => Err(self.pos()),
        }
    }
    fn expr(&mut self, k: usize) -> Result<Expr, usize> {
        if k == LEVELS.len() {
            return self.unary();
        }
        let mut left = self.expr(k + 1)?;
        loop {
            let op = match self.peek() {
                Tok::Sym(s) => LEVELS[k].iter().find(|x| **x == *s).copied(),
                _ => None,
            };
            match op {
                Some(op) => {
                    let op: &'static str = match op {
                        "||" => "||",
                        "&&" => "&&",
                        "==" => "==",
                        "!=" => "!=",
                        "<" => "<",
                        "<=" => "<=",
                        ">" => ">",
                        ">=" => ">=",
                        "+" => "+",
                        "-" => "-",
                        "*" => "*",
                        "/" => "/",
                        _ => "%",
                    };
                    self.advance();
                    let right = self.expr(k + 1)?;
                    left = Expr::Bin(op, Box::new(left), Box::new(right));
                }
                None => break,
            }
        }
        Ok(left)
    }
    fn unary(&mut self) -> Result<Expr, usize> {
        match self.peek().clone() {
            Tok::Sym("-") => {
                self.advance();
                Ok(Expr::Neg(Box::new(self.unary()?)))
            }
            Tok::Sym("!") => {
                self.advance();
                Ok(Expr::Not(Box::new(self.unary()?)))
            }
            Tok::Num(v) => {
                self.advance();
                Ok(Expr::Num(v))
            }
            Tok::Name(n) => {
                self.advance();
                Ok(Expr::Var(n))
            }
            Tok::Sym("(") => {
                self.advance();
                let e = self.expr(0)?;
                self.expect(")")?;
                Ok(e)
            }
            _ => Err(self.pos()),
        }
    }
}

struct Machine {
    vars: HashMap<String, i64>,
    out: Vec<i64>,
    steps: u32,
}

impl Machine {
    fn step(&mut self) -> Result<(), i64> {
        if self.steps >= 5000 {
            return Err(4);
        }
        self.steps += 1;
        Ok(())
    }
    fn exec(&mut self, stmts: &[Stmt]) -> Result<bool, i64> {
        for s in stmts {
            self.step()?;
            match s {
                Stmt::Assign(n, e) => {
                    let v = self.eval(e)?;
                    self.vars.insert(n.clone(), v);
                }
                Stmt::Print(e) => {
                    let v = self.eval(e)?;
                    if self.out.len() >= 30 {
                        return Err(5);
                    }
                    self.out.push(v);
                }
                Stmt::If(c, b, eb) => {
                    let cv = self.eval(c)?;
                    if cv != 0 {
                        if self.exec(b)? {
                            return Ok(true);
                        }
                    } else if let Some(eb) = eb {
                        if self.exec(eb)? {
                            return Ok(true);
                        }
                    }
                }
                Stmt::While(c, b) => loop {
                    self.step()?;
                    let cv = self.eval(c)?;
                    if cv == 0 {
                        break;
                    }
                    if self.exec(b)? {
                        break;
                    }
                },
                Stmt::Break => return Ok(true),
            }
        }
        Ok(false)
    }
    fn eval(&mut self, e: &Expr) -> Result<i64, i64> {
        match e {
            Expr::Num(v) => Ok(*v),
            Expr::Var(n) => self.vars.get(n).copied().ok_or(1),
            Expr::Neg(x) => {
                let v = self.eval(x)?;
                v.checked_neg().ok_or(3)
            }
            Expr::Not(x) => {
                let v = self.eval(x)?;
                Ok((v == 0) as i64)
            }
            Expr::Bin(op, l, r) => {
                let a = self.eval(l)?;
                match *op {
                    "&&" => {
                        if a == 0 {
                            return Ok(0);
                        }
                        let b = self.eval(r)?;
                        return Ok((b != 0) as i64);
                    }
                    "||" => {
                        if a != 0 {
                            return Ok(1);
                        }
                        let b = self.eval(r)?;
                        return Ok((b != 0) as i64);
                    }
                    _ => {}
                }
                let b = self.eval(r)?;
                match *op {
                    "==" => Ok((a == b) as i64),
                    "!=" => Ok((a != b) as i64),
                    "<" => Ok((a < b) as i64),
                    "<=" => Ok((a <= b) as i64),
                    ">" => Ok((a > b) as i64),
                    ">=" => Ok((a >= b) as i64),
                    "+" => a.checked_add(b).ok_or(3),
                    "-" => a.checked_sub(b).ok_or(3),
                    "*" => a.checked_mul(b).ok_or(3),
                    "/" => {
                        if b == 0 {
                            return Err(2);
                        }
                        let q = a.checked_div(b).ok_or(3)?;
                        let r = a.wrapping_rem(b);
                        if r != 0 && ((r < 0) != (b < 0)) {
                            Ok(q - 1)
                        } else {
                            Ok(q)
                        }
                    }
                    _ => {
                        if b == 0 {
                            return Err(2);
                        }
                        let r = a.wrapping_rem(b);
                        if r != 0 && ((r < 0) != (b < 0)) {
                            Ok(r + b)
                        } else {
                            Ok(r)
                        }
                    }
                }
            }
        }
    }
}

pub fn mini_lang(src: &[i64]) -> Vec<i64> {
    let bytes: Vec<u8> = src.iter().map(|&c| c as u8).collect();
    let toks = tokenize(&bytes);
    let mut p = Parser { toks, i: 0 };
    let prog = match p.program() {
        Ok(v) => v,
        Err(pos) => return vec![-1, pos as i64],
    };
    let mut m = Machine { vars: HashMap::new(), out: Vec::new(), steps: 0 };
    let code = match m.exec(&prog) {
        Ok(_) => 0,
        Err(c) => c,
    };
    let mut res = vec![code];
    res.extend(m.out);
    res
}
