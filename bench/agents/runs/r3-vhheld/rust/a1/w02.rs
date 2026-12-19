#[derive(Debug, Clone)]
enum Node {
    // set of members as inclusive ranges; negated flag
    Class(Vec<(i64, i64)>, bool),
    Seq(Vec<Node>),
    Alt(Vec<Node>),
    Rep(Box<Node>, usize, Option<usize>),
}

struct Parser<'a> {
    p: &'a [i64],
    pos: usize,
}

fn is_quant(c: i64) -> bool {
    c == '*' as i64 || c == '+' as i64 || c == '?' as i64 || c == '{' as i64
}

impl<'a> Parser<'a> {
    fn peek(&self) -> Option<i64> {
        self.p.get(self.pos).copied()
    }

    fn alt(&mut self) -> Result<Node, ()> {
        let mut seqs = vec![self.seq()?];
        while self.peek() == Some('|' as i64) {
            self.pos += 1;
            seqs.push(self.seq()?);
        }
        Ok(Node::Alt(seqs))
    }

    fn seq(&mut self) -> Result<Node, ()> {
        let mut pieces = Vec::new();
        loop {
            let c = match self.peek() {
                None => break,
                Some(c) => c,
            };
            if c == ')' as i64 || c == '|' as i64 {
                break;
            }
            if is_quant(c) {
                return Err(());
            }
            let atom = self.atom()?;
            let piece = match self.peek() {
                Some(q) if is_quant(q) => {
                    let (lo, hi) = self.quant()?;
                    Node::Rep(Box::new(atom), lo, hi)
                }
                _ => atom,
            };
            pieces.push(piece);
        }
        Ok(Node::Seq(pieces))
    }

    fn digits(&mut self) -> Result<usize, ()> {
        let mut v = 0usize;
        let mut cnt = 0;
        while cnt < 2 {
            match self.peek() {
                Some(c) if c >= '0' as i64 && c <= '9' as i64 => {
                    v = v * 10 + (c - '0' as i64) as usize;
                    cnt += 1;
                    self.pos += 1;
                }
                _ => break,
            }
        }
        if cnt == 0 {
            Err(())
        } else {
            Ok(v)
        }
    }

    fn quant(&mut self) -> Result<(usize, Option<usize>), ()> {
        let c = self.peek().ok_or(())?;
        self.pos += 1;
        if c == '*' as i64 {
            return Ok((0, None));
        }
        if c == '+' as i64 {
            return Ok((1, None));
        }
        if c == '?' as i64 {
            return Ok((0, Some(1)));
        }
        // '{'
        let m = self.digits()?;
        let (lo, hi) = match self.peek() {
            Some(x) if x == '}' as i64 => {
                self.pos += 1;
                (m, Some(m))
            }
            Some(x) if x == ',' as i64 => {
                self.pos += 1;
                match self.peek() {
                    Some(y) if y == '}' as i64 => {
                        self.pos += 1;
                        (m, None)
                    }
                    _ => {
                        let n = self.digits()?;
                        if self.peek() != Some('}' as i64) {
                            return Err(());
                        }
                        self.pos += 1;
                        (m, Some(n))
                    }
                }
            }
            _ => return Err(()),
        };
        if lo > 20 {
            return Err(());
        }
        if let Some(h) = hi {
            if h > 20 || lo > h {
                return Err(());
            }
        }
        Ok((lo, hi))
    }

    fn atom(&mut self) -> Result<Node, ()> {
        let c = self.peek().ok_or(())?;
        if c == '(' as i64 {
            self.pos += 1;
            let a = self.alt()?;
            if self.peek() != Some(')' as i64) {
                return Err(());
            }
            self.pos += 1;
            return Ok(a);
        }
        if c == '.' as i64 {
            self.pos += 1;
            return Ok(Node::Class(vec![], true));
        }
        if c == '[' as i64 {
            self.pos += 1;
            return self.class();
        }
        if c == '\\' as i64 {
            let e = *self.p.get(self.pos + 1).ok_or(())?;
            self.pos += 2;
            return Ok(Node::Class(vec![(e, e)], false));
        }
        self.pos += 1;
        Ok(Node::Class(vec![(c, c)], false))
    }

    // reads one class element (single char or backslash escape)
    fn element(&mut self) -> Result<i64, ()> {
        let c = self.peek().ok_or(())?;
        if c == '\\' as i64 {
            let e = *self.p.get(self.pos + 1).ok_or(())?;
            self.pos += 2;
            Ok(e)
        } else {
            self.pos += 1;
            Ok(c)
        }
    }

    fn class(&mut self) -> Result<Node, ()> {
        let mut neg = false;
        if self.peek() == Some('^' as i64) {
            neg = true;
            self.pos += 1;
        }
        let mut ranges = Vec::new();
        let mut first = true;
        loop {
            let c = self.peek().ok_or(())?;
            if c == ']' as i64 && !first {
                self.pos += 1;
                break;
            }
            first = false;
            let x = self.element()?;
            if self.peek() == Some('-' as i64) {
                if let Some(&nx) = self.p.get(self.pos + 1) {
                    if nx != ']' as i64 {
                        self.pos += 1;
                        let y = self.element()?;
                        if x > y {
                            return Err(());
                        }
                        ranges.push((x, y));
                        continue;
                    }
                }
            }
            ranges.push((x, x));
        }
        Ok(Node::Class(ranges, neg))
    }
}

fn compose(a: &[u64], b: &[u64]) -> Vec<u64> {
    let mut r = vec![0u64; a.len()];
    for s in 0..a.len() {
        let mut bits = a[s];
        let mut acc = 0u64;
        while bits != 0 {
            let e = bits.trailing_zeros() as usize;
            bits &= bits - 1;
            acc |= b[e];
        }
        r[s] = acc;
    }
    r
}

fn star(a: &[u64]) -> Vec<u64> {
    let mut r = vec![0u64; a.len()];
    for s in 0..a.len() {
        let mut set = 1u64 << s;
        loop {
            let mut new = set;
            let mut bits = set;
            while bits != 0 {
                let e = bits.trailing_zeros() as usize;
                bits &= bits - 1;
                new |= a[e];
            }
            if new == set {
                break;
            }
            set = new;
        }
        r[s] = set;
    }
    r
}

fn eval(node: &Node, text: &[i64]) -> Vec<u64> {
    let l = text.len();
    let ident: Vec<u64> = (0..=l).map(|s| 1u64 << s).collect();
    match node {
        Node::Class(ranges, neg) => (0..=l)
            .map(|s| {
                if s < l {
                    let c = text[s];
                    let inside = ranges.iter().any(|&(lo, hi)| lo <= c && c <= hi);
                    if inside != *neg {
                        1u64 << (s + 1)
                    } else {
                        0
                    }
                } else {
                    0
                }
            })
            .collect(),
        Node::Seq(ps) => {
            let mut r = ident;
            for p in ps {
                let t = eval(p, text);
                r = compose(&r, &t);
            }
            r
        }
        Node::Alt(xs) => {
            let mut r = vec![0u64; l + 1];
            for x in xs {
                let t = eval(x, text);
                for i in 0..=l {
                    r[i] |= t[i];
                }
            }
            r
        }
        Node::Rep(inner, lo, hi) => {
            let a = eval(inner, text);
            let mut r = ident;
            for _ in 0..*lo {
                r = compose(&r, &a);
            }
            match hi {
                None => compose(&r, &star(&a)),
                Some(h) => {
                    let mut acc = r.clone();
                    let mut cur = r;
                    for _ in *lo..*h {
                        cur = compose(&cur, &a);
                        for i in 0..=l {
                            acc[i] |= cur[i];
                        }
                    }
                    acc
                }
            }
        }
    }
}

pub fn regex_match(pat: &[i64], text: &[i64]) -> i64 {
    let mut p = Parser { p: pat, pos: 0 };
    let node = match p.alt() {
        Ok(n) => n,
        Err(()) => return -1,
    };
    if p.pos != pat.len() {
        return -1;
    }
    let t = eval(&node, text);
    if t[0] & (1u64 << text.len()) != 0 {
        1
    } else {
        0
    }
}
