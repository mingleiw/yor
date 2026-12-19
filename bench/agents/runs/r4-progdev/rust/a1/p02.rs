// Task p02: spreadsheet

#[derive(Clone, Copy, PartialEq, Debug)]
enum Tok {
    Num(i128),
    Cell(usize),
    Func(u8), // b'S' SUM, b'N' MIN, b'X' MAX, b'I' IF
    Sym(u8),
}

enum E {
    Num(i128),
    Cell(usize),
    Neg(Box<E>),
    Bin(u8, Box<E>, Box<E>),
    Agg(u8, Vec<Item>),
    If(Box<E>, Box<E>, Box<E>),
}

enum Item {
    Range(usize, usize),
    Ex(E),
}

fn trim_sp(s: &[u8]) -> &[u8] {
    let mut a = 0;
    let mut b = s.len();
    while a < b && s[a] == b' ' {
        a += 1;
    }
    while b > a && s[b - 1] == b' ' {
        b -= 1;
    }
    &s[a..b]
}

fn cell_of(s: &[u8]) -> Option<usize> {
    if s.len() == 2 && (b'A'..=b'F').contains(&s[0]) && (b'1'..=b'6').contains(&s[1]) {
        Some(((s[1] - b'1') as usize) * 6 + (s[0] - b'A') as usize)
    } else {
        None
    }
}

fn tokenize(s: &[u8]) -> Option<Vec<Tok>> {
    let mut v = Vec::new();
    let mut i = 0;
    while i < s.len() {
        let c = s[i];
        if c == b' ' {
            i += 1;
        } else if c.is_ascii_digit() {
            let st = i;
            while i < s.len() && s[i].is_ascii_digit() {
                i += 1;
            }
            if i - st > 15 {
                return None;
            }
            let mut n: i128 = 0;
            for &d in &s[st..i] {
                n = n * 10 + (d - b'0') as i128;
            }
            v.push(Tok::Num(n));
        } else if c.is_ascii_uppercase() {
            let st = i;
            while i < s.len() && (s[i].is_ascii_uppercase() || s[i].is_ascii_digit()) {
                i += 1;
            }
            let w = &s[st..i];
            let t = match w {
                b"SUM" => Tok::Func(b'S'),
                b"MIN" => Tok::Func(b'N'),
                b"MAX" => Tok::Func(b'X'),
                b"IF" => Tok::Func(b'I'),
                _ => Tok::Cell(cell_of(w)?),
            };
            v.push(t);
        } else if b"+-*/(),:".contains(&c) {
            v.push(Tok::Sym(c));
            i += 1;
        } else {
            return None;
        }
    }
    Some(v)
}

struct P<'a> {
    t: &'a [Tok],
    i: usize,
}

impl<'a> P<'a> {
    fn peek(&self) -> Option<Tok> {
        self.t.get(self.i).copied()
    }
    fn eat(&mut self, c: u8) -> bool {
        if self.peek() == Some(Tok::Sym(c)) {
            self.i += 1;
            true
        } else {
            false
        }
    }
    fn expr(&mut self) -> Option<E> {
        let mut l = self.term()?;
        loop {
            if self.eat(b'+') {
                let r = self.term()?;
                l = E::Bin(b'+', Box::new(l), Box::new(r));
            } else if self.eat(b'-') {
                let r = self.term()?;
                l = E::Bin(b'-', Box::new(l), Box::new(r));
            } else {
                return Some(l);
            }
        }
    }
    fn term(&mut self) -> Option<E> {
        let mut l = self.unary()?;
        loop {
            if self.eat(b'*') {
                let r = self.unary()?;
                l = E::Bin(b'*', Box::new(l), Box::new(r));
            } else if self.eat(b'/') {
                let r = self.unary()?;
                l = E::Bin(b'/', Box::new(l), Box::new(r));
            } else {
                return Some(l);
            }
        }
    }
    fn unary(&mut self) -> Option<E> {
        if self.eat(b'-') {
            let u = self.unary()?;
            Some(E::Neg(Box::new(u)))
        } else {
            self.primary()
        }
    }
    fn primary(&mut self) -> Option<E> {
        let t = self.peek()?;
        self.i += 1;
        match t {
            Tok::Num(n) => Some(E::Num(n)),
            Tok::Cell(c) => Some(E::Cell(c)),
            Tok::Sym(b'(') => {
                let e = self.expr()?;
                if !self.eat(b')') {
                    return None;
                }
                Some(e)
            }
            Tok::Func(b'I') => {
                if !self.eat(b'(') {
                    return None;
                }
                let c = self.expr()?;
                if !self.eat(b',') {
                    return None;
                }
                let a = self.expr()?;
                if !self.eat(b',') {
                    return None;
                }
                let b = self.expr()?;
                if !self.eat(b')') {
                    return None;
                }
                Some(E::If(Box::new(c), Box::new(a), Box::new(b)))
            }
            Tok::Func(f) => {
                if !self.eat(b'(') {
                    return None;
                }
                let mut items = vec![self.item()?];
                while self.eat(b',') {
                    items.push(self.item()?);
                }
                if !self.eat(b')') {
                    return None;
                }
                Some(E::Agg(f, items))
            }
            _ => None,
        }
    }
    fn item(&mut self) -> Option<Item> {
        if let (Some(Tok::Cell(a)), Some(Tok::Sym(b':'))) =
            (self.t.get(self.i).copied(), self.t.get(self.i + 1).copied())
        {
            if let Some(Tok::Cell(b)) = self.t.get(self.i + 2).copied() {
                self.i += 3;
                return Some(Item::Range(a, b));
            }
            return None;
        }
        Some(Item::Ex(self.expr()?))
    }
}

fn range_cells(a: usize, b: usize) -> Vec<usize> {
    let (ra, ca) = (a / 6, a % 6);
    let (rb, cb) = (b / 6, b % 6);
    let (r0, r1) = (ra.min(rb), ra.max(rb));
    let (c0, c1) = (ca.min(cb), ca.max(cb));
    let mut v = Vec::new();
    for r in r0..=r1 {
        for c in c0..=c1 {
            v.push(r * 6 + c);
        }
    }
    v
}

fn refs(e: &E, out: &mut Vec<usize>) {
    match e {
        E::Num(_) => {}
        E::Cell(c) => out.push(*c),
        E::Neg(u) => refs(u, out),
        E::Bin(_, a, b) => {
            refs(a, out);
            refs(b, out);
        }
        E::Agg(_, items) => {
            for it in items {
                match it {
                    Item::Range(a, b) => out.extend(range_cells(*a, *b)),
                    Item::Ex(x) => refs(x, out),
                }
            }
        }
        E::If(c, a, b) => {
            refs(c, out);
            refs(a, out);
            refs(b, out);
        }
    }
}

type R = Result<i128, i64>;
const LIM: i128 = 1_000_000_000_000_000;

fn chk(v: i128) -> R {
    if v > LIM || v < -LIM {
        Err(3)
    } else {
        Ok(v)
    }
}

struct Ev<'a> {
    exprs: &'a [Option<E>],
    cyc: &'a [bool],
    memo: Vec<Option<R>>,
}

impl<'a> Ev<'a> {
    fn cell(&mut self, c: usize) -> R {
        let exprs = self.exprs;
        match &exprs[c] {
            None => Ok(0),
            Some(e) => {
                if self.cyc[c] {
                    return Err(1);
                }
                if let Some(r) = self.memo[c] {
                    return r;
                }
                let r = self.eval(e);
                self.memo[c] = Some(r);
                r
            }
        }
    }
    fn eval(&mut self, e: &E) -> R {
        match e {
            E::Num(n) => Ok(*n),
            E::Cell(c) => self.cell(*c),
            E::Neg(u) => self.eval(u).map(|v| -v),
            E::Bin(op, a, b) => {
                let a = self.eval(a);
                let b = self.eval(b);
                let a = a?;
                let b = b?;
                match op {
                    b'+' => chk(a + b),
                    b'-' => chk(a - b),
                    b'*' => chk(a * b),
                    _ => {
                        if b == 0 {
                            return Err(2);
                        }
                        let mut q = a / b;
                        if a % b != 0 && ((a < 0) != (b < 0)) {
                            q -= 1;
                        }
                        chk(q)
                    }
                }
            }
            E::Agg(f, items) => {
                let mut vals: Vec<R> = Vec::new();
                for it in items {
                    match it {
                        Item::Range(a, b) => {
                            for c in range_cells(*a, *b) {
                                let v = self.cell(c);
                                vals.push(v);
                            }
                        }
                        Item::Ex(x) => {
                            let v = self.eval(x);
                            vals.push(v);
                        }
                    }
                }
                let mut nums = Vec::new();
                for v in vals {
                    nums.push(v?);
                }
                match f {
                    b'S' => chk(nums.iter().sum()),
                    b'N' => Ok(*nums.iter().min().unwrap()),
                    _ => Ok(*nums.iter().max().unwrap()),
                }
            }
            E::If(c, a, b) => {
                let c = self.eval(c)?;
                if c != 0 {
                    self.eval(a)
                } else {
                    self.eval(b)
                }
            }
        }
    }
}

pub fn spreadsheet(src: &[i64]) -> Vec<i64> {
    let bytes: Vec<u8> = src.iter().map(|&c| c as u8).collect();
    let mut exprs: Vec<Option<E>> = (0..36).map(|_| None).collect();
    for (i, line) in bytes.split(|&c| c == b'\n').enumerate() {
        let lno = (i + 1) as i64;
        if line.iter().all(|&c| c == b' ') {
            continue;
        }
        let eq = match line.iter().position(|&c| c == b'=') {
            Some(p) => p,
            None => return vec![-1, lno, 1],
        };
        let cell = match cell_of(trim_sp(&line[..eq])) {
            Some(c) => c,
            None => return vec![-1, lno, 1],
        };
        if exprs[cell].is_some() {
            return vec![-1, lno, 2];
        }
        let toks = match tokenize(&line[eq + 1..]) {
            Some(t) => t,
            None => return vec![-1, lno, 3],
        };
        let mut p = P { t: &toks, i: 0 };
        let e = match p.expr() {
            Some(e) if p.i == toks.len() => e,
            _ => return vec![-1, lno, 3],
        };
        exprs[cell] = Some(e);
    }

    // Graph among defined cells.
    let mut adj: Vec<Vec<usize>> = vec![Vec::new(); 36];
    for c in 0..36 {
        if let Some(e) = &exprs[c] {
            let mut r = Vec::new();
            refs(e, &mut r);
            r.retain(|&d| exprs[d].is_some());
            r.sort();
            r.dedup();
            adj[c] = r;
        }
    }
    let mut cyc = vec![false; 36];
    for s in 0..36 {
        if exprs[s].is_none() {
            continue;
        }
        let mut seen = vec![false; 36];
        let mut stack: Vec<usize> = adj[s].clone();
        while let Some(x) = stack.pop() {
            if x == s {
                cyc[s] = true;
                break;
            }
            if seen[x] {
                continue;
            }
            seen[x] = true;
            stack.extend(adj[x].iter().copied());
        }
    }

    let mut ev = Ev {
        exprs: &exprs,
        cyc: &cyc,
        memo: vec![None; 36],
    };
    let mut out = Vec::with_capacity(72);
    for c in 0..36 {
        if exprs[c].is_none() {
            out.push(0);
            out.push(0);
        } else {
            match ev.cell(c) {
                Ok(v) => {
                    out.push(1);
                    out.push(v as i64);
                }
                Err(e) => {
                    out.push(2);
                    out.push(e);
                }
            }
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn run(s: &str) -> Vec<i64> {
        spreadsheet(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    fn get(v: &[i64], name: &str) -> (i64, i64) {
        let c = cell_of(name.as_bytes()).unwrap();
        (v[2 * c], v[2 * c + 1])
    }
    #[test]
    fn basics() {
        let v = run("");
        assert_eq!(v, vec![0; 72]);
        let v = run("A1=1\nB1=A1+2");
        assert_eq!(get(&v, "A1"), (1, 1));
        assert_eq!(get(&v, "B1"), (1, 3));
        assert_eq!(get(&v, "C1"), (0, 0));
        let v = run("A1=B1\nB1=A1");
        assert_eq!(get(&v, "A1"), (2, 1));
        assert_eq!(get(&v, "B1"), (2, 1));
        assert_eq!(get(&run("A1=7/0"), "A1"), (2, 2));
        assert_eq!(get(&run("A1=-7/2"), "A1"), (1, -4));
        assert_eq!(get(&run("A1=7/-2"), "A1"), (1, -4));
        assert_eq!(get(&run("A1=-(7/2)"), "A1"), (1, -3));
        assert_eq!(get(&run("A1=6/-2"), "A1"), (1, -3));
        assert_eq!(get(&run("A1 = 2--3*4"), "A1"), (1, 14));
        let v = run("A1=SUM(B3:A2)\nA2=1\nB3=5");
        assert_eq!(get(&v, "A1"), (1, 6));
        assert_eq!(get(&run("A1=IF(0,1/0,5)"), "A1"), (1, 5));
        assert_eq!(get(&run("A1=999999999999999*2"), "A1"), (2, 3));
        assert_eq!(get(&run("A1=999999999999999+1"), "A1"), (1, 1000000000000000));
        assert_eq!(get(&run("A1=999999999999999+2"), "A1"), (2, 3));
        assert_eq!(get(&run("A1=999999999999999+2-1"), "A1"), (2, 3));
        assert_eq!(get(&run("A1=-999999999999999-1"), "A1"), (1, -1000000000000000));
        assert_eq!(get(&run("A1=A1"), "A1"), (2, 1));
        assert_eq!(get(&run("A1=IF(1,5,A1)"), "A1"), (2, 1));
        let v = run("A1=B1\nB1=C1\nC1=B1\nD1=IF(0,B1,7)");
        assert_eq!(get(&v, "A1"), (2, 1));
        assert_eq!(get(&v, "B1"), (2, 1));
        assert_eq!(get(&v, "D1"), (1, 7));
        let v = run("A1=SUM(B1:C1)\nB1=1/0\nC1=C1");
        assert_eq!(get(&v, "A1"), (2, 2));
        let v = run("A1=MIN(3,F6,-2)+MAX(A2:A3, 4)");
        assert_eq!(get(&v, "A1"), (1, 2));
        let v = run("A1=SUM(A2:A3)\nA2=999999999999999+1\nA3=1");
        assert_eq!(get(&v, "A2"), (1, 1000000000000000));
        assert_eq!(get(&v, "A1"), (2, 3));
        assert_eq!(run("A1=1000000000000000"), vec![-1, 1, 3]);
        let v = run("A1=SUM(A2:A3, 1/0)\nA2=999999999999999*9\nA3=A3");
        assert_eq!(get(&v, "A1"), (2, 3));
        let v = run("A1=(999999999999999*9)/0");
        assert_eq!(get(&v, "A1"), (2, 3));
        let v = run("A1=1/0+F1\nF1=F1");
        assert_eq!(get(&v, "A1"), (2, 2));
        let v = run("A1=SUM(999999999999999,1,-5)");
        assert_eq!(get(&v, "A1"), (1, 999999999999995));
        let v = run("A1=SUM(999999999999999,2)");
        assert_eq!(get(&v, "A1"), (2, 3));
    }
    #[test]
    fn errors() {
        assert_eq!(run("A1=1\nA1=2"), vec![-1, 2, 2]);
        assert_eq!(run("G1=1"), vec![-1, 1, 1]);
        assert_eq!(run("A1=foo"), vec![-1, 1, 3]);
        assert_eq!(run("A1=1234567890123456"), vec![-1, 1, 3]);
        assert_eq!(run("\n  \nA1"), vec![-1, 3, 1]);
        assert_eq!(run("A1="), vec![-1, 1, 3]);
        assert_eq!(run("A1=A1:B2"), vec![-1, 1, 3]);
        assert_eq!(run("A1=SUM(A1:B2+1)"), vec![-1, 1, 3]);
        assert_eq!(run("A1=SUM()"), vec![-1, 1, 3]);
        assert_eq!(run("A1=IF(1,2)"), vec![-1, 1, 3]);
        assert_eq!(run("A1=A12"), vec![-1, 1, 3]);
        assert_eq!(run("A1=1 2"), vec![-1, 1, 3]);
        assert_eq!(run("A1=(1"), vec![-1, 1, 3]);
        assert_eq!(run("A1=1=2"), vec![-1, 1, 3]);
        assert_eq!(run("a1=1"), vec![-1, 1, 1]);
        assert_eq!(run(" B2 =  SUM( A1 : A3 , 2 ) ")[2 * 7], 1);
        assert_eq!(run("A1=x\nA1=1"), vec![-1, 1, 3]);
        assert_eq!(run("A1=SUM"), vec![-1, 1, 3]);
        assert_eq!(get(&run("A1=000000000000005"), "A1"), (1, 5));
    }
}
