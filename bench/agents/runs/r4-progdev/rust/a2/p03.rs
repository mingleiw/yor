#[derive(Clone, Debug, PartialEq)]
enum Tok {
    Num(i64),
    Id(Vec<u8>),
    Kw(&'static str),
    Sym(&'static str),
    Invalid,
}

struct T {
    t: Tok,
    pos: usize,
}

const KWS: [&str; 16] = [
    "SELECT", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT", "OFFSET", "AND", "OR",
    "NOT", "COUNT", "SUM", "MIN", "MAX",
];

fn tokenize(q: &[u8]) -> Vec<T> {
    let mut out = Vec::new();
    let mut i = 0usize;
    while i < q.len() {
        let ch = q[i];
        if ch == b' ' {
            i += 1;
            continue;
        }
        let start = i;
        if ch.is_ascii_digit() {
            let mut v: i64 = 0;
            while i < q.len() && q[i].is_ascii_digit() {
                v = (v * 10 + (q[i] - b'0') as i64).min(10_000_000);
                i += 1;
            }
            out.push(T { t: Tok::Num(v), pos: start });
        } else if ch.is_ascii_lowercase() {
            while i < q.len() && q[i].is_ascii_lowercase() {
                i += 1;
            }
            out.push(T { t: Tok::Id(q[start..i].to_vec()), pos: start });
        } else if ch.is_ascii_uppercase() {
            while i < q.len() && q[i].is_ascii_uppercase() {
                i += 1;
            }
            let w = &q[start..i];
            match KWS.iter().find(|k| k.as_bytes() == w) {
                Some(k) => out.push(T { t: Tok::Kw(k), pos: start }),
                None => {
                    out.push(T { t: Tok::Invalid, pos: start });
                    break;
                }
            }
        } else {
            let next = if i + 1 < q.len() { q[i + 1] } else { 0 };
            let sym: Option<&'static str> = match (ch, next) {
                (b'<', b'=') => Some("<="),
                (b'>', b'=') => Some(">="),
                (b'<', b'>') => Some("<>"),
                (b',', _) => Some(","),
                (b'(', _) => Some("("),
                (b')', _) => Some(")"),
                (b'*', _) => Some("*"),
                (b'+', _) => Some("+"),
                (b'-', _) => Some("-"),
                (b'=', _) => Some("="),
                (b'<', _) => Some("<"),
                (b'>', _) => Some(">"),
                _ => None,
            };
            match sym {
                Some(s) => {
                    i += s.len();
                    out.push(T { t: Tok::Sym(s), pos: start });
                }
                None => {
                    out.push(T { t: Tok::Invalid, pos: start });
                    break;
                }
            }
        }
    }
    out
}

#[derive(Debug)]
enum Expr {
    Num(i64),
    Col(Vec<u8>),
    Neg(Box<Expr>),
    Add(Box<Expr>, Box<Expr>),
    Sub(Box<Expr>, Box<Expr>),
    Mul(Box<Expr>, Box<Expr>),
}

#[derive(Debug)]
enum Cond {
    Or(Box<Cond>, Box<Cond>),
    And(Box<Cond>, Box<Cond>),
    Not(Box<Cond>),
    Cmp(Expr, &'static str, Expr),
}

#[derive(Debug)]
enum Item {
    Count,
    Sum(Expr),
    Min(Expr),
    Max(Expr),
    E(Expr),
}

struct Parser<'a> {
    toks: &'a [T],
    idx: usize,
    qlen: usize,
    nums: Vec<i64>,
    idents: Vec<Vec<u8>>,
}

type R<X> = Result<X, usize>;

impl<'a> Parser<'a> {
    fn peek(&self) -> Option<&Tok> {
        self.toks.get(self.idx).map(|t| &t.t)
    }
    fn fail<X>(&self) -> R<X> {
        Err(match self.toks.get(self.idx) {
            Some(t) => t.pos,
            None => self.qlen,
        })
    }
    fn is_kw(&self, k: &str) -> bool {
        matches!(self.peek(), Some(Tok::Kw(x)) if *x == k)
    }
    fn is_sym(&self, s: &str) -> bool {
        matches!(self.peek(), Some(Tok::Sym(x)) if *x == s)
    }
    fn expect_kw(&mut self, k: &str) -> R<()> {
        if self.is_kw(k) {
            self.idx += 1;
            Ok(())
        } else {
            self.fail()
        }
    }
    fn expect_sym(&mut self, s: &str) -> R<()> {
        if self.is_sym(s) {
            self.idx += 1;
            Ok(())
        } else {
            self.fail()
        }
    }
    fn number(&mut self) -> R<i64> {
        if let Some(Tok::Num(v)) = self.peek() {
            let v = *v;
            self.idx += 1;
            self.nums.push(v);
            Ok(v)
        } else {
            self.fail()
        }
    }
    fn ident(&mut self) -> R<Vec<u8>> {
        if let Some(Tok::Id(v)) = self.peek() {
            let v = v.clone();
            self.idx += 1;
            self.idents.push(v.clone());
            Ok(v)
        } else {
            self.fail()
        }
    }
    fn factor(&mut self) -> R<Expr> {
        if self.is_sym("-") {
            self.idx += 1;
            let f = self.factor()?;
            return Ok(Expr::Neg(Box::new(f)));
        }
        match self.peek() {
            Some(Tok::Num(_)) => Ok(Expr::Num(self.number()?)),
            Some(Tok::Id(_)) => Ok(Expr::Col(self.ident()?)),
            _ => self.fail(),
        }
    }
    fn term(&mut self) -> R<Expr> {
        let mut e = self.factor()?;
        while self.is_sym("*") {
            self.idx += 1;
            let f = self.factor()?;
            e = Expr::Mul(Box::new(e), Box::new(f));
        }
        Ok(e)
    }
    fn expr(&mut self) -> R<Expr> {
        let mut e = self.term()?;
        loop {
            if self.is_sym("+") {
                self.idx += 1;
                let f = self.term()?;
                e = Expr::Add(Box::new(e), Box::new(f));
            } else if self.is_sym("-") {
                self.idx += 1;
                let f = self.term()?;
                e = Expr::Sub(Box::new(e), Box::new(f));
            } else {
                return Ok(e);
            }
        }
    }
    fn cond(&mut self) -> R<Cond> {
        let mut c = self.conj()?;
        while self.is_kw("OR") {
            self.idx += 1;
            let d = self.conj()?;
            c = Cond::Or(Box::new(c), Box::new(d));
        }
        Ok(c)
    }
    fn conj(&mut self) -> R<Cond> {
        let mut c = self.neg()?;
        while self.is_kw("AND") {
            self.idx += 1;
            let d = self.neg()?;
            c = Cond::And(Box::new(c), Box::new(d));
        }
        Ok(c)
    }
    fn neg(&mut self) -> R<Cond> {
        if self.is_kw("NOT") {
            self.idx += 1;
            let c = self.neg()?;
            return Ok(Cond::Not(Box::new(c)));
        }
        if self.is_sym("(") {
            self.idx += 1;
            let c = self.cond()?;
            self.expect_sym(")")?;
            return Ok(c);
        }
        let a = self.expr()?;
        let op = match self.peek() {
            Some(Tok::Sym(s)) if ["=", "<>", "<", "<=", ">", ">="].contains(s) => *s,
            _ => return self.fail(),
        };
        self.idx += 1;
        let b = self.expr()?;
        Ok(Cond::Cmp(a, op, b))
    }
    fn item(&mut self) -> R<Item> {
        if self.is_kw("COUNT") {
            self.idx += 1;
            self.expect_sym("(")?;
            self.expect_sym("*")?;
            self.expect_sym(")")?;
            return Ok(Item::Count);
        }
        for k in ["SUM", "MIN", "MAX"] {
            if self.is_kw(k) {
                self.idx += 1;
                self.expect_sym("(")?;
                let e = self.expr()?;
                self.expect_sym(")")?;
                return Ok(match k {
                    "SUM" => Item::Sum(e),
                    "MIN" => Item::Min(e),
                    _ => Item::Max(e),
                });
            }
        }
        Ok(Item::E(self.expr()?))
    }
}

struct Query {
    star: bool,
    items: Vec<Item>,
    wh: Option<Cond>,
    group: Option<Vec<Vec<u8>>>,
    order: Vec<(i64, bool)>,
    limit: Option<i64>,
    offset: Option<i64>,
}

fn parse_query(p: &mut Parser) -> R<Query> {
    p.expect_kw("SELECT")?;
    let mut q = Query { star: false, items: vec![], wh: None, group: None, order: vec![], limit: None, offset: None };
    if p.is_sym("*") {
        p.idx += 1;
        q.star = true;
    } else {
        loop {
            q.items.push(p.item()?);
            if p.is_sym(",") {
                p.idx += 1;
            } else {
                break;
            }
        }
    }
    if p.is_kw("WHERE") {
        p.idx += 1;
        q.wh = Some(p.cond()?);
    }
    if p.is_kw("GROUP") {
        p.idx += 1;
        p.expect_kw("BY")?;
        let mut g = vec![p.ident()?];
        while p.is_sym(",") {
            p.idx += 1;
            g.push(p.ident()?);
        }
        q.group = Some(g);
    }
    if p.is_kw("ORDER") {
        p.idx += 1;
        p.expect_kw("BY")?;
        loop {
            let n = p.number()?;
            let mut desc = false;
            if p.is_kw("ASC") {
                p.idx += 1;
            } else if p.is_kw("DESC") {
                p.idx += 1;
                desc = true;
            }
            q.order.push((n, desc));
            if p.is_sym(",") {
                p.idx += 1;
            } else {
                break;
            }
        }
    }
    if p.is_kw("LIMIT") {
        p.idx += 1;
        q.limit = Some(p.number()?);
        if p.is_kw("OFFSET") {
            p.idx += 1;
            q.offset = Some(p.number()?);
        }
    }
    if p.idx < p.toks.len() {
        return p.fail();
    }
    Ok(q)
}

const BOUND: i128 = 1_000_000_000_000_000_000;

fn chk(v: i128) -> Result<i128, ()> {
    if v < -BOUND || v > BOUND {
        Err(())
    } else {
        Ok(v)
    }
}

fn col_idx(name: &[u8]) -> usize {
    (name[0] - b'a') as usize
}

fn eval(e: &Expr, row: &[i64]) -> Result<i128, ()> {
    match e {
        Expr::Num(v) => Ok(*v as i128),
        Expr::Col(n) => Ok(row[col_idx(n)] as i128),
        Expr::Neg(a) => chk(-eval(a, row)?),
        Expr::Add(a, b) => {
            let x = eval(a, row)?;
            let y = eval(b, row)?;
            chk(x + y)
        }
        Expr::Sub(a, b) => {
            let x = eval(a, row)?;
            let y = eval(b, row)?;
            chk(x - y)
        }
        Expr::Mul(a, b) => {
            let x = eval(a, row)?;
            let y = eval(b, row)?;
            chk(x * y)
        }
    }
}

fn eval_cond(c: &Cond, row: &[i64]) -> Result<bool, ()> {
    match c {
        Cond::Or(a, b) => {
            let x = eval_cond(a, row)?;
            let y = eval_cond(b, row)?;
            Ok(x || y)
        }
        Cond::And(a, b) => {
            let x = eval_cond(a, row)?;
            let y = eval_cond(b, row)?;
            Ok(x && y)
        }
        Cond::Not(a) => Ok(!eval_cond(a, row)?),
        Cond::Cmp(a, op, b) => {
            let x = eval(a, row)?;
            let y = eval(b, row)?;
            Ok(match *op {
                "=" => x == y,
                "<>" => x != y,
                "<" => x < y,
                "<=" => x <= y,
                ">" => x > y,
                _ => x >= y,
            })
        }
    }
}

pub fn sql_query(table: &[i64], q: &[i64]) -> Vec<i64> {
    let qb: Vec<u8> = q.iter().map(|&x| if (0..=255).contains(&x) { x as u8 } else { 0 }).collect();
    let toks = tokenize(&qb);
    let mut p = Parser { toks: &toks, idx: 0, qlen: q.len(), nums: vec![], idents: vec![] };
    let query = match parse_query(&mut p) {
        Ok(x) => x,
        Err(pos) => return vec![-1, pos as i64],
    };
    if table.is_empty() {
        return vec![-2, 1];
    }
    let c = table[0].max(0) as usize;
    let nrows = if c == 0 { 0 } else { (table.len() - 1) / c };
    let rows: Vec<&[i64]> = (0..nrows).map(|r| &table[1 + r * c..1 + (r + 1) * c]).collect();

    // semantic checks
    let valid_id = |n: &[u8]| n.len() == 1 && ((n[0] - b'a') as usize) < c;
    let mut code = 0i64;
    if p.idents.iter().any(|n| !valid_id(n)) {
        code = 1;
    }
    let is_agg = query.group.is_some()
        || query.items.iter().any(|it| !matches!(it, Item::E(_)));
    if code == 0 && is_agg {
        let glist: Vec<Vec<u8>> = query.group.clone().unwrap_or_default();
        let bad = query.star
            || query.items.iter().any(|it| match it {
                Item::E(Expr::Col(n)) => !glist.contains(n),
                Item::E(_) => true,
                _ => false,
            });
        if bad {
            code = 2;
        }
    }
    let k = if query.star { c } else { query.items.len() };
    if code == 0 && query.order.iter().any(|&(n, _)| n == 0 || n as usize > k) {
        code = 3;
    }
    if code == 0 && p.nums.iter().any(|&n| n > 1_000_000) {
        code = 4;
    }
    if code != 0 {
        return vec![-2, code];
    }

    let run = || -> Result<Vec<Vec<i64>>, ()> {
        let mut kept: Vec<&[i64]> = Vec::new();
        for r in &rows {
            let keep = match &query.wh {
                Some(cnd) => eval_cond(cnd, r)?,
                None => true,
            };
            if keep {
                kept.push(r);
            }
        }
        let mut out: Vec<Vec<i64>> = Vec::new();
        if !is_agg {
            for r in &kept {
                if query.star {
                    out.push(r.to_vec());
                } else {
                    let mut row = Vec::with_capacity(k);
                    for it in &query.items {
                        if let Item::E(e) = it {
                            row.push(eval(e, r)? as i64);
                        }
                    }
                    out.push(row);
                }
            }
        } else {
            let mut groups: Vec<(Vec<i64>, Vec<&[i64]>)> = Vec::new();
            match &query.group {
                None => groups.push((vec![], kept.clone())),
                Some(g) => {
                    let gi: Vec<usize> = g.iter().map(|n| col_idx(n)).collect();
                    for r in &kept {
                        let key: Vec<i64> = gi.iter().map(|&i| r[i]).collect();
                        match groups.iter_mut().find(|(kk, _)| *kk == key) {
                            Some(gr) => gr.1.push(r),
                            None => groups.push((key, vec![r])),
                        }
                    }
                }
            }
            for (_, grows) in &groups {
                let mut row = Vec::with_capacity(k);
                for it in &query.items {
                    let v: i128 = match it {
                        Item::Count => grows.len() as i128,
                        Item::Sum(e) => {
                            let mut s: i128 = 0;
                            for r in grows {
                                s = chk(s + eval(e, r)?)?;
                            }
                            s
                        }
                        Item::Min(e) | Item::Max(e) => {
                            let is_min = matches!(it, Item::Min(_));
                            let mut best: Option<i128> = None;
                            for r in grows {
                                let x = eval(e, r)?;
                                best = Some(match best {
                                    None => x,
                                    Some(b) => {
                                        if is_min {
                                            b.min(x)
                                        } else {
                                            b.max(x)
                                        }
                                    }
                                });
                            }
                            best.unwrap_or(0)
                        }
                        Item::E(e) => match grows.first() {
                            Some(r) => eval(e, r)?,
                            None => 0,
                        },
                    };
                    row.push(v as i64);
                }
                out.push(row);
            }
        }
        Ok(out)
    };
    let mut out = match run() {
        Ok(o) => o,
        Err(()) => return vec![-3],
    };
    if !query.order.is_empty() {
        out.sort_by(|x, y| {
            for &(n, desc) in &query.order {
                let i = (n - 1) as usize;
                let o = x[i].cmp(&y[i]);
                let o = if desc { o.reverse() } else { o };
                if o != std::cmp::Ordering::Equal {
                    return o;
                }
            }
            std::cmp::Ordering::Equal
        });
    }
    let off = query.offset.unwrap_or(0).max(0) as usize;
    let mut res: Vec<Vec<i64>> = out.into_iter().skip(off).collect();
    if let Some(l) = query.limit {
        res.truncate(l.max(0) as usize);
    }
    let mut ans = vec![k as i64, res.len() as i64];
    for r in res {
        ans.extend(r);
    }
    ans
}
