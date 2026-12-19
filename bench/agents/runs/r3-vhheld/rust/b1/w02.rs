// Task w02: regex_match

enum W02Node {
    Set(Vec<bool>, bool), // members indexed by code 0..128, negated
    Any,
    Seq(Vec<W02Node>),
    Alt(Vec<W02Node>),
    Rep(Box<W02Node>, usize, Option<usize>),
}

struct W02Parser<'a> {
    p: &'a [i64],
    i: usize,
}

fn w02_is_quant(c: i64) -> bool {
    c == b'*' as i64 || c == b'+' as i64 || c == b'?' as i64 || c == b'{' as i64
}

impl<'a> W02Parser<'a> {
    fn peek(&self) -> Option<i64> {
        self.p.get(self.i).copied()
    }

    fn parse_alt(&mut self) -> Option<W02Node> {
        let mut alts = vec![self.parse_seq()?];
        while self.peek() == Some(b'|' as i64) {
            self.i += 1;
            alts.push(self.parse_seq()?);
        }
        Some(W02Node::Alt(alts))
    }

    fn parse_seq(&mut self) -> Option<W02Node> {
        let mut items = Vec::new();
        loop {
            let c = match self.peek() {
                None => break,
                Some(c) => c,
            };
            if c == b')' as i64 || c == b'|' as i64 {
                break;
            }
            if w02_is_quant(c) {
                return None; // quantifier without an atom
            }
            let atom = self.parse_atom()?;
            let node = match self.peek() {
                Some(q) if w02_is_quant(q) => {
                    let (lo, hi) = self.parse_quant()?;
                    W02Node::Rep(Box::new(atom), lo, hi)
                }
                _ => atom,
            };
            items.push(node);
        }
        Some(W02Node::Seq(items))
    }

    fn parse_num(&mut self) -> Option<usize> {
        let mut v = 0usize;
        let mut cnt = 0;
        while let Some(c) = self.peek() {
            if (b'0' as i64..=b'9' as i64).contains(&c) {
                v = v * 10 + (c - b'0' as i64) as usize;
                cnt += 1;
                self.i += 1;
                if cnt > 2 {
                    return None;
                }
            } else {
                break;
            }
        }
        if cnt == 0 {
            return None;
        }
        if v > 20 {
            return None;
        }
        Some(v)
    }

    fn parse_quant(&mut self) -> Option<(usize, Option<usize>)> {
        let c = self.peek()?;
        self.i += 1;
        if c == b'*' as i64 {
            return Some((0, None));
        }
        if c == b'+' as i64 {
            return Some((1, None));
        }
        if c == b'?' as i64 {
            return Some((0, Some(1)));
        }
        // '{'
        let m = self.parse_num()?;
        match self.peek()? {
            x if x == b'}' as i64 => {
                self.i += 1;
                Some((m, Some(m)))
            }
            x if x == b',' as i64 => {
                self.i += 1;
                if self.peek()? == b'}' as i64 {
                    self.i += 1;
                    return Some((m, None));
                }
                let n = self.parse_num()?;
                if self.peek()? != b'}' as i64 {
                    return None;
                }
                self.i += 1;
                if m > n {
                    return None;
                }
                Some((m, Some(n)))
            }
            _ => None,
        }
    }

    fn parse_atom(&mut self) -> Option<W02Node> {
        let c = self.peek()?;
        self.i += 1;
        if c == b'(' as i64 {
            let inner = self.parse_alt()?;
            if self.peek()? != b')' as i64 {
                return None;
            }
            self.i += 1;
            return Some(inner);
        }
        if c == b'.' as i64 {
            return Some(W02Node::Any);
        }
        if c == b'[' as i64 {
            return self.parse_class();
        }
        if c == b'\\' as i64 {
            let e = self.peek()?;
            self.i += 1;
            return Some(w02_single(e));
        }
        // ')' '|' and quantifiers are handled by the caller; remaining char is literal.
        Some(w02_single(c))
    }

    fn parse_class(&mut self) -> Option<W02Node> {
        let mut neg = false;
        if self.peek()? == b'^' as i64 {
            neg = true;
            self.i += 1;
        }
        let mut mem = vec![false; 128];
        let mut first = true;
        loop {
            let c = self.peek()?;
            if c == b']' as i64 && !first {
                self.i += 1;
                break;
            }
            first = false;
            let x = self.read_elem()?;
            // range?
            if self.peek() == Some(b'-' as i64) {
                if let Some(nc) = self.p.get(self.i + 1).copied() {
                    if nc != b']' as i64 {
                        self.i += 1; // skip '-'
                        let y = self.read_elem()?;
                        if x > y {
                            return None;
                        }
                        for k in x..=y {
                            if (0..128).contains(&k) {
                                mem[k as usize] = true;
                            }
                        }
                        continue;
                    }
                }
            }
            if (0..128).contains(&x) {
                mem[x as usize] = true;
            }
        }
        Some(W02Node::Set(mem, neg))
    }

    fn read_elem(&mut self) -> Option<i64> {
        let c = self.peek()?;
        self.i += 1;
        if c == b'\\' as i64 {
            let e = self.peek()?;
            self.i += 1;
            return Some(e);
        }
        Some(c)
    }
}

fn w02_single(c: i64) -> W02Node {
    let mut mem = vec![false; 128];
    if (0..128).contains(&c) {
        mem[c as usize] = true;
    }
    W02Node::Set(mem, false)
}

type W02Rel = Vec<u32>; // rel[i] = bitmask of end positions reachable from start i

fn w02_ident(n: usize) -> W02Rel {
    (0..=n).map(|i| 1u32 << i).collect()
}

fn w02_compose(a: &W02Rel, b: &W02Rel) -> W02Rel {
    a.iter()
        .map(|&m| {
            let mut r = 0u32;
            let mut mm = m;
            while mm != 0 {
                let j = mm.trailing_zeros() as usize;
                r |= b[j];
                mm &= mm - 1;
            }
            r
        })
        .collect()
}

fn w02_union(a: &W02Rel, b: &W02Rel) -> W02Rel {
    a.iter().zip(b.iter()).map(|(x, y)| x | y).collect()
}

fn w02_eval(node: &W02Node, text: &[i64]) -> W02Rel {
    let n = text.len();
    match node {
        W02Node::Set(mem, neg) => (0..=n)
            .map(|i| {
                if i < n {
                    let c = text[i];
                    let inset = (0..128).contains(&c) && mem[c as usize];
                    if inset != *neg {
                        return 1u32 << (i + 1);
                    }
                }
                0
            })
            .collect(),
        W02Node::Any => (0..=n).map(|i| if i < n { 1u32 << (i + 1) } else { 0 }).collect(),
        W02Node::Seq(items) => {
            let mut r = w02_ident(n);
            for it in items {
                let e = w02_eval(it, text);
                r = w02_compose(&r, &e);
            }
            r
        }
        W02Node::Alt(alts) => {
            let mut r = vec![0u32; n + 1];
            for a in alts {
                let e = w02_eval(a, text);
                r = w02_union(&r, &e);
            }
            r
        }
        W02Node::Rep(inner, lo, hi) => {
            let a = w02_eval(inner, text);
            let mut p = w02_ident(n);
            for _ in 0..*lo {
                p = w02_compose(&p, &a);
            }
            match hi {
                Some(h) => {
                    let mut res = p.clone();
                    let mut cur = p;
                    for _ in *lo..*h {
                        cur = w02_compose(&cur, &a);
                        res = w02_union(&res, &cur);
                    }
                    res
                }
                None => {
                    // reflexive-transitive closure of a
                    let mut st = w02_ident(n);
                    loop {
                        let nx = w02_union(&st, &w02_compose(&st, &a));
                        if nx == st {
                            break;
                        }
                        st = nx;
                    }
                    w02_compose(&p, &st)
                }
            }
        }
    }
}

pub fn regex_match(pat: &[i64], text: &[i64]) -> i64 {
    let mut ps = W02Parser { p: pat, i: 0 };
    let ast = match ps.parse_alt() {
        Some(a) => a,
        None => return -1,
    };
    if ps.i != pat.len() {
        return -1; // unbalanced ')'
    }
    let rel = w02_eval(&ast, text);
    if rel[0] & (1u32 << text.len()) != 0 {
        1
    } else {
        0
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn v(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }
    fn m(p: &str, t: &str) -> i64 {
        regex_match(&v(p), &v(t))
    }

    #[test]
    fn invalid() {
        for p in [
            "*", "a**", "a+?", "a{2}*", "(*a)", "a|*", "a{", "a{,3}", "a{2,1}", "a{x}",
            "a{1,2,3}", "a{123}", "a{21}", "a{1,21}", "(", ")", "a)", "(a", "\\", "a\\", "[",
            "[a", "[]", "[^]", "[z-a]", "[a-\\", "[a\\", "{1}", "a{1", "a{1,", "a{1,2",
            "()*?", "a(|*)",
        ] {
            assert_eq!(m(p, ""), -1, "pattern {:?}", p);
        }
    }

    #[test]
    fn valid() {
        assert_eq!(m("", ""), 1);
        assert_eq!(m("", "a"), 0);
        assert_eq!(m("()", ""), 1);
        assert_eq!(m("()*", ""), 1);
        assert_eq!(m("a|", ""), 1);
        assert_eq!(m("|", ""), 1);
        assert_eq!(m("a*", "aaa"), 1);
        assert_eq!(m("a+", ""), 0);
        assert_eq!(m("a{05}", "aaaaa"), 1);
        assert_eq!(m("a{2,}", "a"), 0);
        assert_eq!(m("a{2,}", "aaaaaaa"), 1);
        assert_eq!(m("a{0,0}", ""), 1);
        assert_eq!(m("a{0}", "a"), 0);
        assert_eq!(m("(ab|c){2,3}", "abcab"), 1);
        assert_eq!(m("(ab|c){2,3}", "c"), 0);
        assert_eq!(m("[]]", "]"), 1);
        assert_eq!(m("[]a]*", "]a]"), 1);
        assert_eq!(m("[^]]", "]"), 0);
        assert_eq!(m("[^]]", "a"), 1);
        assert_eq!(m("[a-c-e]+", "a-eb"), 1);
        assert_eq!(m("[a-c-e]", "d"), 0);
        assert_eq!(m("[-a]", "-"), 1);
        assert_eq!(m("[a-]", "-"), 1);
        assert_eq!(m("[^-]", "-"), 0);
        assert_eq!(m("[\\]]", "]"), 1);
        assert_eq!(m("[\\]-a]", "_"), 1);
        assert_eq!(m("[a-\\z]", "q"), 1);
        assert_eq!(m("\\{", "{"), 1);
        assert_eq!(m("a}", "a}"), 1);
        assert_eq!(m("]", "]"), 1);
        assert_eq!(m("^$-!", "^$-!"), 1);
        assert_eq!(m(".*", "anything goes"), 1);
        assert_eq!(m("(a*)*", "aaaa"), 1);
        assert_eq!(m("(a|b)*c", "ababc"), 1);
        assert_eq!(m("[[]", "["), 1);
        assert_eq!(m("[a-]-", "--"), 1);
        assert_eq!(m("[a^]", "^"), 1);
        assert_eq!(m("\\.", "x"), 0);
        assert_eq!(m("((((a{20}){20}){20}){20})", "a"), 0);
        assert_eq!(m("((((a{0,20}){20}){20}){20}){20}", "aaaaaaaaaaaaaaaaaaaaaaaa"), 1);
    }
}
