#[derive(Clone, Debug, PartialEq)]
enum Tok {
    Num(Option<i64>),
    Name(usize),
    Op(&'static str),
}

enum Expr {
    Num(Option<i64>),
    Var(usize),
    Neg(Box<Expr>),
    Not(Box<Expr>),
    Bin(&'static str, Box<Expr>, Box<Expr>),
}

struct Stmt {
    target: Option<usize>,
    expr: Expr,
}

fn tokenize(s: &[i64]) -> Option<Vec<Tok>> {
    let mut toks = Vec::new();
    let mut i = 0;
    let n = s.len();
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
        let next = if i + 1 < n { s[i + 1] } else { -1 };
        let two: Option<&'static str> = match (c, next) {
            (42, 42) => Some("**"),
            (60, 60) => Some("<<"),
            (62, 62) => Some(">>"),
            _ => None,
        };
        if let Some(op) = two {
            toks.push(Tok::Op(op));
            i += 2;
            continue;
        }
        let one: &'static str = match c {
            43 => "+",
            45 => "-",
            42 => "*",
            47 => "/",
            37 => "%",
            38 => "&",
            124 => "|",
            94 => "^",
            126 => "~",
            61 => "=",
            59 => ";",
            40 => "(",
            41 => ")",
            _ => return None,
        };
        toks.push(Tok::Op(one));
        i += 1;
    }
    Some(toks)
}

struct Parser {
    toks: Vec<Tok>,
    pos: usize,
}

impl Parser {
    fn peek_op(&self, op: &str) -> bool {
        matches!(self.toks.get(self.pos), Some(Tok::Op(o)) if *o == op)
    }
    fn program(&mut self) -> Option<Vec<Stmt>> {
        let mut stmts = vec![self.stmt()?];
        while self.peek_op(";") {
            self.pos += 1;
            stmts.push(self.stmt()?);
        }
        if self.pos != self.toks.len() {
            return None;
        }
        Some(stmts)
    }
    fn stmt(&mut self) -> Option<Stmt> {
        if let (Some(Tok::Name(v)), Some(Tok::Op("="))) =
            (self.toks.get(self.pos), self.toks.get(self.pos + 1))
        {
            let v = *v;
            self.pos += 2;
            let e = self.expr()?;
            return Some(Stmt { target: Some(v), expr: e });
        }
        let e = self.expr()?;
        Some(Stmt { target: None, expr: e })
    }
    fn binlevel(
        &mut self,
        ops: &[&'static str],
        next: fn(&mut Parser) -> Option<Expr>,
    ) -> Option<Expr> {
        let mut left = next(self)?;
        loop {
            let mut found = None;
            for &op in ops {
                if self.peek_op(op) {
                    found = Some(op);
                    break;
                }
            }
            match found {
                Some(op) => {
                    self.pos += 1;
                    let right = next(self)?;
                    left = Expr::Bin(op, Box::new(left), Box::new(right));
                }
                None => return Some(left),
            }
        }
    }
    fn expr(&mut self) -> Option<Expr> {
        self.binlevel(&["|"], Parser::xor)
    }
    fn xor(&mut self) -> Option<Expr> {
        self.binlevel(&["^"], Parser::and)
    }
    fn and(&mut self) -> Option<Expr> {
        self.binlevel(&["&"], Parser::shift)
    }
    fn shift(&mut self) -> Option<Expr> {
        self.binlevel(&["<<", ">>"], Parser::sum)
    }
    fn sum(&mut self) -> Option<Expr> {
        self.binlevel(&["+", "-"], Parser::product)
    }
    fn product(&mut self) -> Option<Expr> {
        self.binlevel(&["*", "/", "%"], Parser::unary)
    }
    fn unary(&mut self) -> Option<Expr> {
        if self.peek_op("-") {
            self.pos += 1;
            return Some(Expr::Neg(Box::new(self.unary()?)));
        }
        if self.peek_op("~") {
            self.pos += 1;
            return Some(Expr::Not(Box::new(self.unary()?)));
        }
        self.power()
    }
    fn power(&mut self) -> Option<Expr> {
        let base = self.primary()?;
        if self.peek_op("**") {
            self.pos += 1;
            let e = self.unary()?;
            return Some(Expr::Bin("**", Box::new(base), Box::new(e)));
        }
        Some(base)
    }
    fn primary(&mut self) -> Option<Expr> {
        match self.toks.get(self.pos).cloned() {
            Some(Tok::Num(v)) => {
                self.pos += 1;
                Some(Expr::Num(v))
            }
            Some(Tok::Name(v)) => {
                self.pos += 1;
                Some(Expr::Var(v))
            }
            Some(Tok::Op("(")) => {
                self.pos += 1;
                let e = self.expr()?;
                if !self.peek_op(")") {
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

fn pow(a: i64, b: i64) -> Result<i64, i64> {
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
    if b >= 64 {
        return Err(3);
    }
    let limit: i128 = 1i128 << 63;
    let mut r: i128 = 1;
    for _ in 0..b {
        r *= a as i128;
        if r.abs() > limit {
            return Err(3);
        }
    }
    fit(r)
}

fn eval(e: &Expr, vars: &[Option<i64>; 26]) -> Result<i64, i64> {
    match e {
        Expr::Num(v) => v.ok_or(3),
        Expr::Var(i) => vars[*i].ok_or(6),
        Expr::Neg(x) => {
            let v = eval(x, vars)?;
            fit(-(v as i128))
        }
        Expr::Not(x) => {
            let v = eval(x, vars)?;
            Ok(!v)
        }
        Expr::Bin(op, l, r) => {
            let a = eval(l, vars)?;
            let b = eval(r, vars)?;
            let (a1, b1) = (a as i128, b as i128);
            match *op {
                "+" => fit(a1 + b1),
                "-" => fit(a1 - b1),
                "*" => fit(a1 * b1),
                "/" => {
                    if b == 0 {
                        Err(2)
                    } else {
                        fit(a1.div_euclid(b1))
                    }
                }
                "%" => {
                    if b == 0 {
                        Err(2)
                    } else {
                        fit(a1.rem_euclid(b1))
                    }
                }
                "&" => Ok(a & b),
                "|" => Ok(a | b),
                "^" => Ok(a ^ b),
                "<<" => {
                    if !(0..=63).contains(&b) {
                        Err(5)
                    } else {
                        fit(a1 * (1i128 << b))
                    }
                }
                ">>" => {
                    if !(0..=63).contains(&b) {
                        Err(5)
                    } else {
                        Ok(a >> b)
                    }
                }
                "**" => pow(a, b),
                _ => unreachable!(),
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
        match eval(&st.expr, &vars) {
            Ok(v) => {
                if let Some(t) = st.target {
                    vars[t] = Some(v);
                }
                last = v;
            }
            Err(code) => return vec![code, 0],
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
        assert_eq!(c("   "), vec![1, 0]);
        assert_eq!(c("1"), vec![0, 1]);
        assert_eq!(c(" 2 ** 3 ** 2 "), vec![0, 512]);
        assert_eq!(c("-2 ** 2"), vec![0, -4]);
        assert_eq!(c("2 ** -1"), vec![4, 0]);
        assert_eq!(c("2 ** - 1 ; 1/0"), vec![4, 0]);
        assert_eq!(c("1;"), vec![1, 0]);
        assert_eq!(c("a = b = 1"), vec![1, 0]);
        assert_eq!(c("a = 3; b = a * 2; b - 1"), vec![0, 5]);
        assert_eq!(c("7 / -2"), vec![0, -3]);
        assert_eq!(c("7 % -2"), vec![0, 1]);
        assert_eq!(c("-7 / 2"), vec![0, -4]);
        assert_eq!(c("-7 % 2"), vec![0, 1]);
        assert_eq!(c("-7 / -2"), vec![0, 4]);
        assert_eq!(c("-7 % -2"), vec![0, 1]);
        assert_eq!(c("-9223372036854775807 - 1"), vec![0, i64::MIN]);
        assert_eq!(c("-9223372036854775808"), vec![3, 0]);
        assert_eq!(c("(-9223372036854775807 - 1) / -1"), vec![3, 0]);
        assert_eq!(c("(-9223372036854775807 - 1) % -1"), vec![0, 0]);
        assert_eq!(c("(-2) ** 63"), vec![0, i64::MIN]);
        assert_eq!(c("2 ** 63"), vec![3, 0]);
        assert_eq!(c("0 ** 0"), vec![0, 1]);
        assert_eq!(c("0 ** 99999999999"), vec![0, 0]);
        assert_eq!(c("(-1) ** 99999999999"), vec![0, -1]);
        assert_eq!(c("2 ** 99999999999"), vec![3, 0]);
        assert_eq!(c("1 << 64"), vec![5, 0]);
        assert_eq!(c("1 << 63"), vec![3, 0]);
        assert_eq!(c("-1 << 63"), vec![0, i64::MIN]);
        assert_eq!(c("-7 >> 1"), vec![0, -4]);
        assert_eq!(c("1 >> -1"), vec![5, 0]);
        assert_eq!(c("~5"), vec![0, -6]);
        assert_eq!(c("6 & 3 | 8 ^ 1"), vec![0, 11]);
        assert_eq!(c("x"), vec![6, 0]);
        assert_eq!(c("x + 1/0"), vec![6, 0]);
        assert_eq!(c("1/0 + x"), vec![2, 0]);
        assert_eq!(c("ab"), vec![1, 0]);
        assert_eq!(c("1 + 1/0; $"), vec![1, 0]);
        assert_eq!(c("2 * * 3"), vec![1, 0]);
        assert_eq!(c("1 < 2"), vec![1, 0]);
        assert_eq!(c("(1"), vec![1, 0]);
        assert_eq!(c("()"), vec![1, 0]);
        assert_eq!(c("a=1;a=a+1;a"), vec![0, 2]);
        assert_eq!(c("a = a"), vec![6, 0]);
        assert_eq!(c("00000000000000000000000000005"), vec![0, 5]);
        assert_eq!(c("99999999999999999999 * 0"), vec![3, 0]);
        assert_eq!(c("1 2"), vec![1, 0]);
        assert_eq!(c("2**3**"), vec![1, 0]);
        assert_eq!(c("--3"), vec![0, 3]);
        assert_eq!(c("-~3"), vec![0, 4]);
        assert_eq!(c("2 ** ~0"), vec![4, 0]);
        assert_eq!(c("1 - - 1"), vec![0, 2]);
        assert_eq!(c("(a) = 1"), vec![1, 0]);
        assert_eq!(c("3 = 1"), vec![1, 0]);
        assert_eq!(c("-(9223372036854775807) - 2"), vec![3, 0]);
        assert_eq!(c("3037000500 * 3037000500"), vec![3, 0]);
        assert_eq!(c("(-3) ** 39"), vec![0, -4052555153018976267]);
        assert_eq!(c("3 ** 40"), vec![3, 0]);
    }
}
