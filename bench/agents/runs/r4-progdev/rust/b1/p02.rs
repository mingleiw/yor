#[derive(Clone, Debug, PartialEq)]
enum Tk {
    Num(i128),
    Cell(usize),
    Agg(u8),
    If,
    Sym(u8),
}

#[derive(Debug)]
enum Ex {
    Num(i128),
    Cell(usize),
    Neg(Box<Ex>),
    Bin(u8, Box<Ex>, Box<Ex>),
    Agg(u8, Vec<It>),
    If(Box<Ex>, Box<Ex>, Box<Ex>),
}

#[derive(Debug)]
enum It {
    Range(usize, usize),
    E(Ex),
}

const LIM: i128 = 1_000_000_000_000_000;

fn cell_name(s: &[u8]) -> Option<usize> {
    if s.len() == 2 && (b'A'..=b'F').contains(&s[0]) && (b'1'..=b'6').contains(&s[1]) {
        Some((s[1] - b'1') as usize * 6 + (s[0] - b'A') as usize)
    } else {
        None
    }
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

fn tokenize(s: &[u8]) -> Option<Vec<Tk>> {
    let mut v = Vec::new();
    let mut i = 0;
    while i < s.len() {
        let c = s[i];
        if c == b' ' {
            i += 1;
            continue;
        }
        if c.is_ascii_digit() {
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
            v.push(Tk::Num(n));
            continue;
        }
        if c.is_ascii_uppercase() {
            let st = i;
            while i < s.len() && (s[i].is_ascii_uppercase() || s[i].is_ascii_digit()) {
                i += 1;
            }
            let w = &s[st..i];
            let t = if let Some(cc) = cell_name(w) {
                Tk::Cell(cc)
            } else if w == b"SUM" {
                Tk::Agg(0)
            } else if w == b"MIN" {
                Tk::Agg(1)
            } else if w == b"MAX" {
                Tk::Agg(2)
            } else if w == b"IF" {
                Tk::If
            } else {
                return None;
            };
            v.push(t);
            continue;
        }
        match c {
            b'+' | b'-' | b'*' | b'/' | b'(' | b')' | b',' | b':' => {
                v.push(Tk::Sym(c));
                i += 1;
            }
            _ => return None,
        }
    }
    Some(v)
}

struct P<'a> {
    t: &'a [Tk],
    i: usize,
}

impl<'a> P<'a> {
    fn peek_sym(&self, c: u8) -> bool {
        matches!(self.t.get(self.i), Some(Tk::Sym(x)) if *x == c)
    }
    fn expect(&mut self, c: u8) -> Option<()> {
        if self.peek_sym(c) {
            self.i += 1;
            Some(())
        } else {
            None
        }
    }
    fn expr(&mut self) -> Option<Ex> {
        let mut l = self.term()?;
        loop {
            if self.peek_sym(b'+') || self.peek_sym(b'-') {
                let op = match self.t[self.i] {
                    Tk::Sym(x) => x,
                    _ => unreachable!(),
                };
                self.i += 1;
                let r = self.term()?;
                l = Ex::Bin(op, Box::new(l), Box::new(r));
            } else {
                return Some(l);
            }
        }
    }
    fn term(&mut self) -> Option<Ex> {
        let mut l = self.unary()?;
        loop {
            if self.peek_sym(b'*') || self.peek_sym(b'/') {
                let op = match self.t[self.i] {
                    Tk::Sym(x) => x,
                    _ => unreachable!(),
                };
                self.i += 1;
                let r = self.unary()?;
                l = Ex::Bin(op, Box::new(l), Box::new(r));
            } else {
                return Some(l);
            }
        }
    }
    fn unary(&mut self) -> Option<Ex> {
        if self.peek_sym(b'-') {
            self.i += 1;
            let u = self.unary()?;
            Some(Ex::Neg(Box::new(u)))
        } else {
            self.primary()
        }
    }
    fn primary(&mut self) -> Option<Ex> {
        let tok = self.t.get(self.i)?.clone();
        self.i += 1;
        match tok {
            Tk::Num(n) => Some(Ex::Num(n)),
            Tk::Cell(c) => Some(Ex::Cell(c)),
            Tk::Sym(b'(') => {
                let e = self.expr()?;
                self.expect(b')')?;
                Some(e)
            }
            Tk::Agg(k) => {
                self.expect(b'(')?;
                let mut items = vec![self.item()?];
                while self.peek_sym(b',') {
                    self.i += 1;
                    items.push(self.item()?);
                }
                self.expect(b')')?;
                Some(Ex::Agg(k, items))
            }
            Tk::If => {
                self.expect(b'(')?;
                let c = self.expr()?;
                self.expect(b',')?;
                let a = self.expr()?;
                self.expect(b',')?;
                let b = self.expr()?;
                self.expect(b')')?;
                Some(Ex::If(Box::new(c), Box::new(a), Box::new(b)))
            }
            _ => None,
        }
    }
    fn item(&mut self) -> Option<It> {
        if let (Some(Tk::Cell(a)), Some(Tk::Sym(b':'))) = (self.t.get(self.i), self.t.get(self.i + 1)) {
            let a = *a;
            match self.t.get(self.i + 2) {
                Some(Tk::Cell(b)) => {
                    let b = *b;
                    self.i += 3;
                    return Some(It::Range(a, b));
                }
                _ => return None,
            }
        }
        Some(It::E(self.expr()?))
    }
}

fn range_cells(a: usize, b: usize) -> Vec<usize> {
    let (ra, ca) = (a / 6, a % 6);
    let (rb, cb) = (b / 6, b % 6);
    let mut v = Vec::new();
    for r in ra.min(rb)..=ra.max(rb) {
        for c in ca.min(cb)..=ca.max(cb) {
            v.push(r * 6 + c);
        }
    }
    v
}

fn collect_refs(e: &Ex, out: &mut Vec<usize>) {
    match e {
        Ex::Num(_) => {}
        Ex::Cell(c) => out.push(*c),
        Ex::Neg(u) => collect_refs(u, out),
        Ex::Bin(_, a, b) => {
            collect_refs(a, out);
            collect_refs(b, out);
        }
        Ex::Agg(_, items) => {
            for it in items {
                match it {
                    It::Range(a, b) => out.extend(range_cells(*a, *b)),
                    It::E(x) => collect_refs(x, out),
                }
            }
        }
        Ex::If(c, a, b) => {
            collect_refs(c, out);
            collect_refs(a, out);
            collect_refs(b, out);
        }
    }
}

fn rc(v: i128) -> Result<i128, i64> {
    if v < -LIM || v > LIM {
        Err(3)
    } else {
        Ok(v)
    }
}

struct Ctx<'a> {
    exprs: &'a [Option<Ex>],
    cyc: &'a [bool],
    memo: Vec<Option<Result<i128, i64>>>,
}

impl<'a> Ctx<'a> {
    fn cell(&mut self, c: usize) -> Result<i128, i64> {
        let exprs = self.exprs;
        match &exprs[c] {
            None => Ok(0),
            Some(e) => {
                if self.cyc[c] {
                    return Err(1);
                }
                if let Some(v) = self.memo[c] {
                    return v;
                }
                let v = self.eval(e);
                self.memo[c] = Some(v);
                v
            }
        }
    }
    fn eval(&mut self, e: &Ex) -> Result<i128, i64> {
        match e {
            Ex::Num(n) => Ok(*n),
            Ex::Cell(c) => self.cell(*c),
            Ex::Neg(u) => self.eval(u).map(|v| -v),
            Ex::Bin(op, a, b) => {
                let x = self.eval(a);
                let y = self.eval(b);
                let x = x?;
                let y = y?;
                match op {
                    b'+' => rc(x + y),
                    b'-' => rc(x - y),
                    b'*' => rc(x * y),
                    _ => {
                        if y == 0 {
                            return Err(2);
                        }
                        let mut q = x / y;
                        if x % y != 0 && ((x < 0) != (y < 0)) {
                            q -= 1;
                        }
                        rc(q)
                    }
                }
            }
            Ex::Agg(k, items) => {
                let mut vals: Vec<Result<i128, i64>> = Vec::new();
                for it in items {
                    match it {
                        It::Range(a, b) => {
                            for c in range_cells(*a, *b) {
                                let v = self.cell(c);
                                vals.push(v);
                            }
                        }
                        It::E(x) => {
                            let v = self.eval(x);
                            vals.push(v);
                        }
                    }
                }
                let mut nums = Vec::new();
                for v in vals {
                    nums.push(v?);
                }
                match k {
                    0 => rc(nums.iter().sum()),
                    1 => Ok(*nums.iter().min().unwrap()),
                    _ => Ok(*nums.iter().max().unwrap()),
                }
            }
            Ex::If(c, a, b) => {
                let cv = self.eval(c)?;
                if cv != 0 {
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
    let mut exprs: Vec<Option<Ex>> = (0..36).map(|_| None).collect();
    let mut defined = [false; 36];
    for (i, line) in bytes.split(|&c| c == b'\n').enumerate() {
        if line.iter().all(|&c| c == b' ') {
            continue;
        }
        let ln = (i + 1) as i64;
        let eq = match line.iter().position(|&c| c == b'=') {
            Some(p) => p,
            None => return vec![-1, ln, 1],
        };
        let cell = match cell_name(trim_sp(&line[..eq])) {
            Some(c) => c,
            None => return vec![-1, ln, 1],
        };
        if defined[cell] {
            return vec![-1, ln, 2];
        }
        defined[cell] = true;
        let toks = match tokenize(&line[eq + 1..]) {
            Some(t) => t,
            None => return vec![-1, ln, 3],
        };
        let mut p = P { t: &toks, i: 0 };
        let ex = match p.expr() {
            Some(e) if p.i == toks.len() => e,
            _ => return vec![-1, ln, 3],
        };
        exprs[cell] = Some(ex);
    }

    // adjacency among defined cells
    let mut adj: Vec<Vec<usize>> = vec![Vec::new(); 36];
    for c in 0..36 {
        if let Some(e) = &exprs[c] {
            let mut r = Vec::new();
            collect_refs(e, &mut r);
            r.retain(|&x| exprs[x].is_some());
            r.sort_unstable();
            r.dedup();
            adj[c] = r;
        }
    }
    let mut cyc = vec![false; 36];
    for c in 0..36 {
        if exprs[c].is_none() {
            continue;
        }
        let mut vis = [false; 36];
        let mut stack: Vec<usize> = adj[c].clone();
        while let Some(x) = stack.pop() {
            if x == c {
                cyc[c] = true;
                break;
            }
            if vis[x] {
                continue;
            }
            vis[x] = true;
            stack.extend(adj[x].iter().copied());
        }
    }

    let mut ctx = Ctx { exprs: &exprs, cyc: &cyc, memo: vec![None; 36] };
    let mut out = Vec::with_capacity(72);
    for c in 0..36 {
        if exprs[c].is_none() {
            out.push(0);
            out.push(0);
        } else {
            match ctx.cell(c) {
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
