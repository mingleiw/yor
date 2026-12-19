use std::collections::HashMap;

#[derive(Clone, Debug, PartialEq)]
enum Tok {
    Num(i64),
    Name(String),
    Kw(&'static str),
    Sym(&'static str),
    Invalid,
}

struct T {
    tok: Tok,
    pos: usize,
}

const KWS: [&str; 5] = ["if", "else", "while", "print", "break"];
const SYM2: [&str; 6] = ["==", "!=", "<=", ">=", "&&", "||"];
const SYM1: [&str; 15] = ["=", "<", ">", "+", "-", "*", "/", "%", "!", "(", ")", "{", "}", ";", ""];

fn tokenize(src: &[i64]) -> Vec<T> {
    let n = src.len();
    let ch = |i: usize| -> u8 {
        let v = src[i];
        if (0..=127).contains(&v) {
            v as u8
        } else {
            0
        }
    };
    let mut out = Vec::new();
    let mut i = 0;
    while i < n {
        let c = ch(i);
        if c == b' ' || c == b'\n' {
            i += 1;
            continue;
        }
        let start = i;
        if c.is_ascii_digit() {
            let mut v: i64 = 0;
            let mut big = false;
            while i < n && ch(i).is_ascii_digit() {
                if !big {
                    v = v * 10 + (ch(i) - b'0') as i64;
                    if v > 1_000_000_000_000 {
                        big = true;
                    }
                }
                i += 1;
            }
            if big {
                out.push(T { tok: Tok::Invalid, pos: start });
                return out;
            }
            out.push(T { tok: Tok::Num(v), pos: start });
        } else if c.is_ascii_lowercase() {
            let mut w = String::new();
            while i < n && (ch(i).is_ascii_lowercase() || ch(i).is_ascii_digit()) {
                w.push(ch(i) as char);
                i += 1;
            }
            let tok = match KWS.iter().find(|k| **k == w) {
                Some(k) => Tok::Kw(k),
                None => Tok::Name(w),
            };
            out.push(T { tok, pos: start });
        } else {
            if i + 1 < n {
                let s = [c, ch(i + 1)];
                if let Some(k) = SYM2.iter().find(|k| k.as_bytes() == s) {
                    out.push(T { tok: Tok::Sym(k), pos: start });
                    i += 2;
                    continue;
                }
            }
            match SYM1.iter().find(|k| k.len() == 1 && k.as_bytes()[0] == c) {
                Some(k) => {
                    out.push(T { tok: Tok::Sym(k), pos: start });
                    i += 1;
                }
                None => {
                    out.push(T { tok: Tok::Invalid, pos: start });
                    return out;
                }
            }
        }
    }
    out
}

#[derive(Debug)]
enum Expr {
    Num(i64),
    Var(String),
    Neg(Box<Expr>),
    Not(Box<Expr>),
    Bin(&'static str, Box<Expr>, Box<Expr>),
}

#[derive(Debug)]
enum Stmt {
    Assign(String, Expr),
    Print(Expr),
    If(Expr, Vec<Stmt>, Option<Vec<Stmt>>),
    While(Expr, Vec<Stmt>),
    Break,
}

struct P {
    toks: Vec<T>,
    i: usize,
    len: usize,
    depth: usize,
}

impl P {
    fn cur(&self) -> Option<&Tok> {
        self.toks.get(self.i).map(|t| &t.tok)
    }
    fn pos(&self) -> usize {
        self.toks.get(self.i).map(|t| t.pos).unwrap_or(self.len)
    }
    fn is_sym(&self, s: &str) -> bool {
        matches!(self.cur(), Some(Tok::Sym(x)) if *x == s)
    }
    fn expect(&mut self, s: &str) -> Result<(), usize> {
        if self.is_sym(s) {
            self.i += 1;
            Ok(())
        } else {
            Err(self.pos())
        }
    }
    fn program(&mut self) -> Result<Vec<Stmt>, usize> {
        let mut v = Vec::new();
        while self.i < self.toks.len() {
            v.push(self.stmt()?);
        }
        Ok(v)
    }
    fn block(&mut self) -> Result<Vec<Stmt>, usize> {
        self.expect("{")?;
        let mut v = Vec::new();
        loop {
            if self.i >= self.toks.len() {
                return Err(self.len);
            }
            if self.is_sym("}") {
                self.i += 1;
                return Ok(v);
            }
            v.push(self.stmt()?);
        }
    }
    fn stmt(&mut self) -> Result<Stmt, usize> {
        match self.cur().cloned() {
            Some(Tok::Name(n)) => {
                self.i += 1;
                self.expect("=")?;
                let e = self.expr()?;
                self.expect(";")?;
                Ok(Stmt::Assign(n, e))
            }
            Some(Tok::Kw("print")) => {
                self.i += 1;
                let e = self.expr()?;
                self.expect(";")?;
                Ok(Stmt::Print(e))
            }
            Some(Tok::Kw("if")) => {
                self.i += 1;
                let e = self.expr()?;
                let b = self.block()?;
                let mut el = None;
                if matches!(self.cur(), Some(Tok::Kw("else"))) {
                    self.i += 1;
                    el = Some(self.block()?);
                }
                Ok(Stmt::If(e, b, el))
            }
            Some(Tok::Kw("while")) => {
                self.i += 1;
                let e = self.expr()?;
                self.depth += 1;
                let b = self.block()?;
                self.depth -= 1;
                Ok(Stmt::While(e, b))
            }
            Some(Tok::Kw("break")) if self.depth > 0 => {
                self.i += 1;
                self.expect(";")?;
                Ok(Stmt::Break)
            }
            _ => Err(self.pos()),
        }
    }
    fn binlevel(
        &mut self,
        ops: &[&'static str],
        next: fn(&mut P) -> Result<Expr, usize>,
    ) -> Result<Expr, usize> {
        let mut l = next(self)?;
        loop {
            let op = match self.cur() {
                Some(Tok::Sym(s)) if ops.contains(s) => *s,
                _ => return Ok(l),
            };
            self.i += 1;
            let r = next(self)?;
            l = Expr::Bin(op, Box::new(l), Box::new(r));
        }
    }
    fn expr(&mut self) -> Result<Expr, usize> {
        self.binlevel(&["||"], P::and)
    }
    fn and(&mut self) -> Result<Expr, usize> {
        self.binlevel(&["&&"], P::eq)
    }
    fn eq(&mut self) -> Result<Expr, usize> {
        self.binlevel(&["==", "!="], P::rel)
    }
    fn rel(&mut self) -> Result<Expr, usize> {
        self.binlevel(&["<", "<=", ">", ">="], P::add)
    }
    fn add(&mut self) -> Result<Expr, usize> {
        self.binlevel(&["+", "-"], P::mul)
    }
    fn mul(&mut self) -> Result<Expr, usize> {
        self.binlevel(&["*", "/", "%"], P::unary)
    }
    fn unary(&mut self) -> Result<Expr, usize> {
        match self.cur().cloned() {
            Some(Tok::Sym("-")) => {
                self.i += 1;
                Ok(Expr::Neg(Box::new(self.unary()?)))
            }
            Some(Tok::Sym("!")) => {
                self.i += 1;
                Ok(Expr::Not(Box::new(self.unary()?)))
            }
            Some(Tok::Num(v)) => {
                self.i += 1;
                Ok(Expr::Num(v))
            }
            Some(Tok::Name(n)) => {
                self.i += 1;
                Ok(Expr::Var(n))
            }
            Some(Tok::Sym("(")) => {
                self.i += 1;
                let e = self.expr()?;
                self.expect(")")?;
                Ok(e)
            }
            _ => Err(self.pos()),
        }
    }
}

fn floor_div(a: i64, b: i64) -> Result<i64, i64> {
    if b == 0 {
        return Err(2);
    }
    if b == -1 {
        return a.checked_neg().ok_or(3);
    }
    let mut q = a / b;
    if a % b != 0 && ((a < 0) != (b < 0)) {
        q -= 1;
    }
    Ok(q)
}

fn floor_mod(a: i64, b: i64) -> Result<i64, i64> {
    if b == 0 {
        return Err(2);
    }
    if b == -1 {
        return Ok(0);
    }
    let mut r = a % b;
    if r != 0 && ((r < 0) != (b < 0)) {
        r += b;
    }
    Ok(r)
}

struct VM {
    vars: HashMap<String, i64>,
    steps: u32,
    out: Vec<i64>,
}

impl VM {
    fn step(&mut self) -> Result<(), i64> {
        if self.steps >= 5000 {
            return Err(4);
        }
        self.steps += 1;
        Ok(())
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
                    "+" => a.checked_add(b).ok_or(3),
                    "-" => a.checked_sub(b).ok_or(3),
                    "*" => a.checked_mul(b).ok_or(3),
                    "/" => floor_div(a, b),
                    "%" => floor_mod(a, b),
                    "==" => Ok((a == b) as i64),
                    "!=" => Ok((a != b) as i64),
                    "<" => Ok((a < b) as i64),
                    "<=" => Ok((a <= b) as i64),
                    ">" => Ok((a > b) as i64),
                    ">=" => Ok((a >= b) as i64),
                    _ => unreachable!(),
                }
            }
        }
    }
    // returns Ok(true) if a break happened
    fn block(&mut self, b: &[Stmt]) -> Result<bool, i64> {
        for s in b {
            if self.stmt(s)? {
                return Ok(true);
            }
        }
        Ok(false)
    }
    fn stmt(&mut self, s: &Stmt) -> Result<bool, i64> {
        self.step()?;
        match s {
            Stmt::Assign(n, e) => {
                let v = self.eval(e)?;
                self.vars.insert(n.clone(), v);
                Ok(false)
            }
            Stmt::Print(e) => {
                let v = self.eval(e)?;
                if self.out.len() >= 30 {
                    return Err(5);
                }
                self.out.push(v);
                Ok(false)
            }
            Stmt::If(c, t, el) => {
                let v = self.eval(c)?;
                if v != 0 {
                    self.block(t)
                } else if let Some(e) = el {
                    self.block(e)
                } else {
                    Ok(false)
                }
            }
            Stmt::While(c, b) => {
                loop {
                    self.step()?;
                    let v = self.eval(c)?;
                    if v == 0 {
                        break;
                    }
                    if self.block(b)? {
                        break;
                    }
                }
                Ok(false)
            }
            Stmt::Break => Ok(true),
        }
    }
}

pub fn mini_lang(src: &[i64]) -> Vec<i64> {
    let toks = tokenize(src);
    let mut p = P { toks, i: 0, len: src.len(), depth: 0 };
    let prog = match p.program() {
        Ok(v) => v,
        Err(pos) => return vec![-1, pos as i64],
    };
    let mut vm = VM { vars: HashMap::new(), steps: 0, out: Vec::new() };
    let code = match vm.block(&prog) {
        Ok(_) => 0,
        Err(c) => c,
    };
    let mut r = vec![code];
    r.extend(vm.out);
    r
}

#[cfg(test)]
mod tests {
    use super::*;
    fn r(s: &str) -> Vec<i64> {
        let v: Vec<i64> = s.bytes().map(|b| b as i64).collect();
        mini_lang(&v)
    }
    #[test]
    fn t() {
        assert_eq!(r(""), vec![0]);
        assert_eq!(r("print 1;"), vec![0, 1]);
        assert_eq!(r("x = 7 / -2; print x; print -7 % 2; print 7 % -2;"), vec![0, -4, 1, -1]);
        assert_eq!(r("print y;"), vec![1]);
        assert_eq!(r("print 5; print 1/0;"), vec![2, 5]);
        assert_eq!(r("print 1%0;"), vec![2]);
        assert_eq!(r("print 1 2"), vec![-1, 8]);
        assert_eq!(r("print 1"), vec![-1, 7]);
        assert_eq!(r("break;"), vec![-1, 0]);
        assert_eq!(r("while 1 { }"), vec![4]);
        assert_eq!(r("x = 0; while 1 { x = x + 1; if x == 3 { break; } } print x;"), vec![0, 3]);
        assert_eq!(r("print 9999999999999;"), vec![-1, 6]);
        assert_eq!(r("print 1000000000000;"), vec![0, 1000000000000]);
        assert_eq!(r("a & b"), vec![-1, 2]);
        assert_eq!(r("x = 1000000000000 * 1000000000000;"), vec![3]);
        let mut e = vec![5];
        e.extend(0..30);
        assert_eq!(r("i=0; while i < 40 { print i; i = i + 1; }"), e);
        assert_eq!(r("i=0;while i<2498{i=i+1;}print i;"), vec![0, 2498]);
        assert_eq!(r("i=0;while i<2499{i=i+1;}print i;"), vec![4]);
        assert_eq!(r("if 1 { print 1; } else { print 2; }"), vec![0, 1]);
        assert_eq!(r("if 0 { print 1; } else { print 2; }"), vec![0, 2]);
        assert_eq!(r("else"), vec![-1, 0]);
        assert_eq!(r("x = (1;"), vec![-1, 6]);
        assert_eq!(r("while 1 { if 1 { break; } } print 7;"), vec![0, 7]);
        assert_eq!(r("print !0 && 5 || 0;"), vec![0, 1]);
        assert_eq!(r("print 1 && x;"), vec![1]);
        assert_eq!(r("print 0 && x; print 1 || x;"), vec![0, 0, 1]);
        assert_eq!(r("x=1;\nX"), vec![-1, 5]);
        assert_eq!(r("while 1 { break }"), vec![-1, 16]);
        assert_eq!(r("print 2 print"), vec![-1, 8]);
        assert_eq!(r("print 3; }"), vec![-1, 9]);
        assert_eq!(r("while 1 {"), vec![-1, 9]);
        assert_eq!(r("if 1 {} else"), vec![-1, 12]);
        assert_eq!(r("x=-1000000000000*1000000000000;"), vec![3]);
        assert_eq!(r("x=1000000*1000000*1000000*9;print x;y=-x-1;print y;z=y*2;"), vec![3, 9000000000000000000, -9000000000000000001i128 as i64]);
        assert_eq!(r("print 1<2==1; print 3>=3; print 2!=2; print -(3);print --3;"), vec![0, 1, 1, 0, -3, 3]);
        assert_eq!(r("print a1b2 ;"), vec![1]);
        assert_eq!(r("print 12ab;"), vec![-1, 8]);
        assert_eq!(r("while 1 { while 0 {} break; } print 1;"), vec![0, 1]);
        assert_eq!(r("while 0 {} break;"), vec![-1, 11]);
        assert_eq!(floor_div(i64::MIN, -1), Err(3));
        assert_eq!(r("x=0-1000000000000*9223372;print x;y=x-36854775808;print y;print y%-1;print y/1;z=-y;"), vec![3, -9223372000000000000, i64::MIN, 0, i64::MIN]);
        assert_eq!(r("print 1;\n  print 2 ;"), vec![0, 1, 2]);
        assert_eq!(r("x = 1 ;; "), vec![-1, 7]);
        assert_eq!(r("x=3;while x>0{x=x-1;if x==1{break;}else{print x;}}print x;"), vec![0, 2, 1]);
        assert_eq!(r("print (1+2)*3-4/2;print 5 = 5;"), vec![-1, 26]);
        assert_eq!(floor_mod(i64::MIN, -1), Ok(0));
        assert_eq!(floor_div(-7, 2), Ok(-4));
        assert_eq!(floor_mod(i64::MIN, 3), Ok(1));
        assert_eq!(floor_div(i64::MIN, 3), Ok(-3074457345618258603));
    }
}
