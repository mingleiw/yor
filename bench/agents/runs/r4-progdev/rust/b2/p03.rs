#[derive(Clone, Debug, PartialEq)]
enum Tok {
    Num(u64),
    Id(String),
    Kw(&'static str),
    Sym(&'static str),
    Invalid,
    End,
}

const KWS: [&str; 16] = [
    "SELECT", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT", "OFFSET", "AND", "OR",
    "NOT", "COUNT", "SUM", "MIN", "MAX",
];

fn ch_of(v: i64) -> u8 {
    if (0..128).contains(&v) {
        v as u8
    } else {
        0
    }
}

fn tokenize(q: &[i64]) -> Vec<(Tok, usize)> {
    let n = q.len();
    let mut i = 0usize;
    let mut out = Vec::new();
    while i < n {
        let c = ch_of(q[i]);
        if c == b' ' {
            i += 1;
            continue;
        }
        let s = i;
        if c.is_ascii_digit() {
            let mut v: u64 = 0;
            while i < n && ch_of(q[i]).is_ascii_digit() {
                v = (v * 10 + (ch_of(q[i]) - b'0') as u64).min(10_000_000);
                i += 1;
            }
            out.push((Tok::Num(v), s));
        } else if c.is_ascii_lowercase() {
            let mut st = String::new();
            while i < n && ch_of(q[i]).is_ascii_lowercase() {
                st.push(ch_of(q[i]) as char);
                i += 1;
            }
            out.push((Tok::Id(st), s));
        } else if c.is_ascii_uppercase() {
            let mut st = String::new();
            while i < n && ch_of(q[i]).is_ascii_uppercase() {
                st.push(ch_of(q[i]) as char);
                i += 1;
            }
            match KWS.iter().find(|k| **k == st.as_str()) {
                Some(k) => out.push((Tok::Kw(k), s)),
                None => {
                    out.push((Tok::Invalid, s));
                    break;
                }
            }
        } else {
            let next = if i + 1 < n { ch_of(q[i + 1]) } else { 0 };
            let two: Option<&'static str> = match (c, next) {
                (b'<', b'=') => Some("<="),
                (b'>', b'=') => Some(">="),
                (b'<', b'>') => Some("<>"),
                _ => None,
            };
            if let Some(t) = two {
                out.push((Tok::Sym(t), s));
                i += 2;
                continue;
            }
            let one: Option<&'static str> = match c {
                b',' => Some(","),
                b'(' => Some("("),
                b')' => Some(")"),
                b'*' => Some("*"),
                b'+' => Some("+"),
                b'-' => Some("-"),
                b'=' => Some("="),
                b'<' => Some("<"),
                b'>' => Some(">"),
                _ => None,
            };
            match one {
                Some(t) => {
                    out.push((Tok::Sym(t), s));
                    i += 1;
                }
                None => {
                    out.push((Tok::Invalid, s));
                    break;
                }
            }
        }
    }
    out
}

#[derive(Clone, Debug)]
enum Ex {
    Num(u64),
    Col(String),
    Neg(Box<Ex>),
    Bin(u8, Box<Ex>, Box<Ex>),
}

#[derive(Clone, Debug)]
enum Cd {
    Not(Box<Cd>),
    And(Box<Cd>, Box<Cd>),
    Or(Box<Cd>, Box<Cd>),
    Cmp(&'static str, Ex, Ex),
}

#[derive(Clone, Debug)]
enum Item {
    Count,
    Sum(Ex),
    Min(Ex),
    Max(Ex),
    E(Ex),
}

struct Query {
    star: bool,
    items: Vec<Item>,
    wh: Option<Cd>,
    group: Option<Vec<String>>,
    order: Vec<(u64, bool)>,
    limit: Option<u64>,
    offset: Option<u64>,
}

struct Parser {
    toks: Vec<(Tok, usize)>,
    idx: usize,
    qlen: usize,
}

type PR<T> = Result<T, usize>;

impl Parser {
    fn peek(&self) -> (Tok, usize) {
        if self.idx < self.toks.len() {
            self.toks[self.idx].clone()
        } else {
            (Tok::End, self.qlen)
        }
    }
    fn pos(&self) -> usize {
        self.peek().1
    }
    fn is_kw(&self, k: &str) -> bool {
        matches!(self.peek().0, Tok::Kw(x) if x == k)
    }
    fn is_sym(&self, k: &str) -> bool {
        matches!(self.peek().0, Tok::Sym(x) if x == k)
    }
    fn expect_kw(&mut self, k: &str) -> PR<()> {
        if self.is_kw(k) {
            self.idx += 1;
            Ok(())
        } else {
            Err(self.pos())
        }
    }
    fn expect_sym(&mut self, k: &str) -> PR<()> {
        if self.is_sym(k) {
            self.idx += 1;
            Ok(())
        } else {
            Err(self.pos())
        }
    }
    fn expect_num(&mut self) -> PR<u64> {
        match self.peek() {
            (Tok::Num(v), _) => {
                self.idx += 1;
                Ok(v)
            }
            (_, p) => Err(p),
        }
    }
    fn expect_id(&mut self) -> PR<String> {
        match self.peek() {
            (Tok::Id(s), _) => {
                self.idx += 1;
                Ok(s)
            }
            (_, p) => Err(p),
        }
    }

    fn query(&mut self) -> PR<Query> {
        self.expect_kw("SELECT")?;
        let mut star = false;
        let mut items = Vec::new();
        if self.is_sym("*") {
            self.idx += 1;
            star = true;
        } else {
            items.push(self.item()?);
            while self.is_sym(",") {
                self.idx += 1;
                items.push(self.item()?);
            }
        }
        let mut wh = None;
        if self.is_kw("WHERE") {
            self.idx += 1;
            wh = Some(self.cond()?);
        }
        let mut group = None;
        if self.is_kw("GROUP") {
            self.idx += 1;
            self.expect_kw("BY")?;
            let mut g = vec![self.expect_id()?];
            while self.is_sym(",") {
                self.idx += 1;
                g.push(self.expect_id()?);
            }
            group = Some(g);
        }
        let mut order = Vec::new();
        if self.is_kw("ORDER") {
            self.idx += 1;
            self.expect_kw("BY")?;
            order.push(self.okey()?);
            while self.is_sym(",") {
                self.idx += 1;
                order.push(self.okey()?);
            }
        }
        let mut limit = None;
        let mut offset = None;
        if self.is_kw("LIMIT") {
            self.idx += 1;
            limit = Some(self.expect_num()?);
            if self.is_kw("OFFSET") {
                self.idx += 1;
                offset = Some(self.expect_num()?);
            }
        }
        match self.peek() {
            (Tok::End, _) => {}
            (_, p) => return Err(p),
        }
        Ok(Query { star, items, wh, group, order, limit, offset })
    }

    fn okey(&mut self) -> PR<(u64, bool)> {
        let n = self.expect_num()?;
        let mut desc = false;
        if self.is_kw("ASC") {
            self.idx += 1;
        } else if self.is_kw("DESC") {
            self.idx += 1;
            desc = true;
        }
        Ok((n, desc))
    }

    fn item(&mut self) -> PR<Item> {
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

    fn cond(&mut self) -> PR<Cd> {
        let mut l = self.conj()?;
        while self.is_kw("OR") {
            self.idx += 1;
            let r = self.conj()?;
            l = Cd::Or(Box::new(l), Box::new(r));
        }
        Ok(l)
    }
    fn conj(&mut self) -> PR<Cd> {
        let mut l = self.neg()?;
        while self.is_kw("AND") {
            self.idx += 1;
            let r = self.neg()?;
            l = Cd::And(Box::new(l), Box::new(r));
        }
        Ok(l)
    }
    fn neg(&mut self) -> PR<Cd> {
        if self.is_kw("NOT") {
            self.idx += 1;
            return Ok(Cd::Not(Box::new(self.neg()?)));
        }
        if self.is_sym("(") {
            self.idx += 1;
            let c = self.cond()?;
            self.expect_sym(")")?;
            return Ok(c);
        }
        let a = self.expr()?;
        let op = match self.peek() {
            (Tok::Sym(s), _) if ["=", "<>", "<", "<=", ">", ">="].contains(&s) => s,
            (_, p) => return Err(p),
        };
        self.idx += 1;
        let b = self.expr()?;
        Ok(Cd::Cmp(op, a, b))
    }
    fn expr(&mut self) -> PR<Ex> {
        let mut l = self.term()?;
        loop {
            let op = if self.is_sym("+") {
                b'+'
            } else if self.is_sym("-") {
                b'-'
            } else {
                break;
            };
            self.idx += 1;
            let r = self.term()?;
            l = Ex::Bin(op, Box::new(l), Box::new(r));
        }
        Ok(l)
    }
    fn term(&mut self) -> PR<Ex> {
        let mut l = self.factor()?;
        while self.is_sym("*") {
            self.idx += 1;
            let r = self.factor()?;
            l = Ex::Bin(b'*', Box::new(l), Box::new(r));
        }
        Ok(l)
    }
    fn factor(&mut self) -> PR<Ex> {
        match self.peek() {
            (Tok::Sym("-"), _) => {
                self.idx += 1;
                Ok(Ex::Neg(Box::new(self.factor()?)))
            }
            (Tok::Num(v), _) => {
                self.idx += 1;
                Ok(Ex::Num(v))
            }
            (Tok::Id(s), _) => {
                self.idx += 1;
                Ok(Ex::Col(s))
            }
            (_, p) => Err(p),
        }
    }
}

fn ex_ids<'a>(e: &'a Ex, out: &mut Vec<&'a str>) {
    match e {
        Ex::Num(_) => {}
        Ex::Col(s) => out.push(s),
        Ex::Neg(a) => ex_ids(a, out),
        Ex::Bin(_, a, b) => {
            ex_ids(a, out);
            ex_ids(b, out);
        }
    }
}
fn cd_ids<'a>(c: &'a Cd, out: &mut Vec<&'a str>) {
    match c {
        Cd::Not(a) => cd_ids(a, out),
        Cd::And(a, b) | Cd::Or(a, b) => {
            cd_ids(a, out);
            cd_ids(b, out);
        }
        Cd::Cmp(_, a, b) => {
            ex_ids(a, out);
            ex_ids(b, out);
        }
    }
}

const BOUND: i128 = 1_000_000_000_000_000_000;

fn chk(v: i128) -> Result<i64, ()> {
    if v > BOUND || v < -BOUND {
        Err(())
    } else {
        Ok(v as i64)
    }
}

fn col_idx(s: &str) -> usize {
    (s.as_bytes()[0] - b'a') as usize
}

fn eval_ex(e: &Ex, row: &[i64]) -> Result<i64, ()> {
    match e {
        Ex::Num(v) => Ok(*v as i64),
        Ex::Col(s) => Ok(row[col_idx(s)]),
        Ex::Neg(a) => {
            let x = eval_ex(a, row)?;
            chk(-(x as i128))
        }
        Ex::Bin(op, a, b) => {
            let x = eval_ex(a, row)? as i128;
            let y = eval_ex(b, row)? as i128;
            chk(match op {
                b'+' => x + y,
                b'-' => x - y,
                _ => x * y,
            })
        }
    }
}

fn eval_cd(c: &Cd, row: &[i64]) -> Result<bool, ()> {
    match c {
        Cd::Not(a) => Ok(!eval_cd(a, row)?),
        Cd::And(a, b) => {
            let x = eval_cd(a, row)?;
            let y = eval_cd(b, row)?;
            Ok(x && y)
        }
        Cd::Or(a, b) => {
            let x = eval_cd(a, row)?;
            let y = eval_cd(b, row)?;
            Ok(x || y)
        }
        Cd::Cmp(op, a, b) => {
            let x = eval_ex(a, row)?;
            let y = eval_ex(b, row)?;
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
    let toks = tokenize(q);
    let max_num = toks
        .iter()
        .filter_map(|(t, _)| if let Tok::Num(v) = t { Some(*v) } else { None })
        .max()
        .unwrap_or(0);
    let mut p = Parser { toks, idx: 0, qlen: q.len() };
    let qr = match p.query() {
        Ok(x) => x,
        Err(pos) => return vec![-1, pos as i64],
    };
    let c: usize = if table.is_empty() { 0 } else { table[0].max(0) as usize };
    let nrows = if c == 0 { 0 } else { (table.len() - 1) / c };
    let rows: Vec<&[i64]> = (0..nrows).map(|r| &table[1 + r * c..1 + (r + 1) * c]).collect();

    // semantic 1
    let mut ids: Vec<&str> = Vec::new();
    for it in &qr.items {
        match it {
            Item::Count => {}
            Item::Sum(e) | Item::Min(e) | Item::Max(e) | Item::E(e) => ex_ids(e, &mut ids),
        }
    }
    if let Some(w) = &qr.wh {
        cd_ids(w, &mut ids);
    }
    if let Some(g) = &qr.group {
        for s in g {
            ids.push(s);
        }
    }
    let valid_col = |s: &str| s.len() == 1 && ((s.as_bytes()[0] - b'a') as usize) < c;
    if ids.iter().any(|s| !valid_col(s)) {
        return vec![-2, 1];
    }
    // semantic 2
    let agg = qr.group.is_some() || qr.items.iter().any(|it| !matches!(it, Item::E(_)));
    if agg {
        if qr.star {
            return vec![-2, 2];
        }
        for it in &qr.items {
            if let Item::E(e) = it {
                let ok = match e {
                    Ex::Col(s) => qr.group.as_ref().map_or(false, |g| g.iter().any(|x| x == s)),
                    _ => false,
                };
                if !ok {
                    return vec![-2, 2];
                }
            }
        }
    }
    let k = if qr.star { c } else { qr.items.len() };
    if qr.order.iter().any(|&(n, _)| n == 0 || n as usize > k) {
        return vec![-2, 3];
    }
    if max_num > 1_000_000 {
        return vec![-2, 4];
    }

    // evaluation
    let mut kept: Vec<&[i64]> = Vec::new();
    for r in &rows {
        let keep = match &qr.wh {
            None => true,
            Some(w) => match eval_cd(w, r) {
                Ok(b) => b,
                Err(()) => return vec![-3],
            },
        };
        if keep {
            kept.push(r);
        }
    }
    let mut res: Vec<Vec<i64>> = Vec::new();
    if !agg {
        for r in &kept {
            if qr.star {
                res.push(r.to_vec());
            } else {
                let mut out = Vec::with_capacity(k);
                for it in &qr.items {
                    if let Item::E(e) = it {
                        match eval_ex(e, r) {
                            Ok(v) => out.push(v),
                            Err(()) => return vec![-3],
                        }
                    }
                }
                res.push(out);
            }
        }
    } else {
        let mut groups: Vec<(Vec<i64>, Vec<&[i64]>)> = Vec::new();
        match &qr.group {
            None => groups.push((vec![], kept.clone())),
            Some(g) => {
                let gi: Vec<usize> = g.iter().map(|s| col_idx(s)).collect();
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
            let mut out = Vec::with_capacity(k);
            for it in &qr.items {
                let v = match it {
                    Item::E(e) => {
                        if let Ex::Col(s) = e {
                            grows[0][col_idx(s)]
                        } else {
                            0
                        }
                    }
                    Item::Count => grows.len() as i64,
                    Item::Sum(e) => {
                        let mut tot: i64 = 0;
                        for r in grows {
                            let x = match eval_ex(e, r) {
                                Ok(v) => v,
                                Err(()) => return vec![-3],
                            };
                            tot = match chk(tot as i128 + x as i128) {
                                Ok(v) => v,
                                Err(()) => return vec![-3],
                            };
                        }
                        tot
                    }
                    Item::Min(e) | Item::Max(e) => {
                        let is_min = matches!(it, Item::Min(_));
                        let mut best: Option<i64> = None;
                        for r in grows {
                            let x = match eval_ex(e, r) {
                                Ok(v) => v,
                                Err(()) => return vec![-3],
                            };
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
                };
                out.push(v);
            }
            res.push(out);
        }
    }
    if !qr.order.is_empty() {
        res.sort_by(|x, y| {
            for &(n, desc) in &qr.order {
                let i = n as usize - 1;
                let o = x[i].cmp(&y[i]);
                let o = if desc { o.reverse() } else { o };
                if o != std::cmp::Ordering::Equal {
                    return o;
                }
            }
            std::cmp::Ordering::Equal
        });
    }
    let off = qr.offset.unwrap_or(0) as usize;
    let res: Vec<Vec<i64>> = match qr.limit {
        Some(l) => res.into_iter().skip(off).take(l as usize).collect(),
        None => res.into_iter().skip(off).collect(),
    };
    let mut out = vec![k as i64, res.len() as i64];
    for r in res {
        out.extend(r);
    }
    out
}
