use std::collections::HashMap;
use std::rc::Rc;

enum Node {
    Int(i64),
    Sym(String),
    List(Vec<Node>),
}

enum Tok {
    LP,
    RP,
    Int(i64),
    Sym(String),
    Bad,
}

const KW: [&str; 5] = ["define", "lambda", "if", "let", "begin"];

fn is_kw(s: &str) -> bool {
    KW.contains(&s)
}

fn sym_char(c: u8) -> bool {
    c.is_ascii_lowercase() || c.is_ascii_digit() || b"+-*/<>=?!_".contains(&c)
}

fn classify(t: &[u8]) -> Tok {
    let neg = !t.is_empty() && t[0] == b'-';
    let digits = if neg { &t[1..] } else { t };
    if !digits.is_empty() && digits.iter().all(|c| c.is_ascii_digit()) {
        let mut v: i64 = 0;
        for &c in digits {
            v = v * 10 + (c - b'0') as i64;
            if v > 1_000_000_000_000 {
                return Tok::Bad;
            }
        }
        return Tok::Int(if neg { -v } else { v });
    }
    if t.iter().all(|&c| sym_char(c)) {
        Tok::Sym(String::from_utf8(t.to_vec()).unwrap())
    } else {
        Tok::Bad
    }
}

fn parse(src: &[u8]) -> Result<Vec<Node>, usize> {
    let n = src.len();
    let mut toks: Vec<(usize, Tok)> = Vec::new();
    let mut i = 0;
    while i < n {
        let c = src[i];
        if c == b' ' || c == b'\n' {
            i += 1;
        } else if c == b';' {
            while i < n && src[i] != b'\n' {
                i += 1;
            }
        } else if c == b'(' {
            toks.push((i, Tok::LP));
            i += 1;
        } else if c == b')' {
            toks.push((i, Tok::RP));
            i += 1;
        } else {
            let s = i;
            while i < n && !matches!(src[i], b' ' | b'\n' | b';' | b'(' | b')') {
                i += 1;
            }
            toks.push((s, classify(&src[s..i])));
        }
    }
    let mut stack: Vec<Vec<Node>> = vec![Vec::new()];
    for (p, t) in toks {
        match t {
            Tok::LP => stack.push(Vec::new()),
            Tok::RP => {
                if stack.len() == 1 {
                    return Err(p);
                }
                let l = stack.pop().unwrap();
                stack.last_mut().unwrap().push(Node::List(l));
            }
            Tok::Int(v) => stack.last_mut().unwrap().push(Node::Int(v)),
            Tok::Sym(s) => stack.last_mut().unwrap().push(Node::Sym(s)),
            Tok::Bad => return Err(p),
        }
    }
    if stack.len() > 1 {
        return Err(n);
    }
    Ok(stack.pop().unwrap())
}

#[derive(Clone)]
enum Val<'a> {
    Int(i64),
    Bi(u8),
    Lam(Rc<Lam<'a>>),
}

struct Lam<'a> {
    params: Vec<&'a str>,
    body: &'a Node,
    env: Env<'a>,
}

struct Scope<'a> {
    vars: Vec<(&'a str, Val<'a>)>,
    parent: Env<'a>,
}

type Env<'a> = Option<Rc<Scope<'a>>>;

struct It<'a> {
    g: HashMap<&'a str, Val<'a>>,
    out: Vec<i64>,
    depth: usize,
    calls: usize,
}

fn name_of(n: &Node) -> Option<&str> {
    if let Node::Sym(s) = n {
        if !is_kw(s) {
            return Some(s.as_str());
        }
    }
    None
}

fn names(n: &Node) -> Option<Vec<&str>> {
    if let Node::List(v) = n {
        let mut r: Vec<&str> = Vec::new();
        for x in v {
            let s = name_of(x)?;
            if r.contains(&s) {
                return None;
            }
            r.push(s);
        }
        Some(r)
    } else {
        None
    }
}

impl<'a> It<'a> {
    fn eval(&mut self, n: &'a Node, env: &Env<'a>, top: bool) -> Result<Val<'a>, i64> {
        match n {
            Node::Int(v) => Ok(Val::Int(*v)),
            Node::Sym(s) => {
                if is_kw(s) {
                    return Err(6);
                }
                let mut cur = env.as_ref();
                while let Some(sc) = cur {
                    for (k, v) in sc.vars.iter() {
                        if *k == s.as_str() {
                            return Ok(v.clone());
                        }
                    }
                    cur = sc.parent.as_ref();
                }
                self.g.get(s.as_str()).cloned().ok_or(1)
            }
            Node::List(items) => {
                if items.is_empty() {
                    return Err(6);
                }
                if let Node::Sym(h) = &items[0] {
                    if is_kw(h) {
                        return self.special(h, items, env, top);
                    }
                }
                let f = self.eval(&items[0], env, false)?;
                let mut args = Vec::with_capacity(items.len() - 1);
                for a in &items[1..] {
                    args.push(self.eval(a, env, false)?);
                }
                self.apply(f, args)
            }
        }
    }

    fn special(&mut self, h: &str, it: &'a [Node], env: &Env<'a>, top: bool) -> Result<Val<'a>, i64> {
        match h {
            "define" => {
                if it.len() != 3 {
                    return Err(6);
                }
                let (name, params) = match &it[1] {
                    Node::Sym(_) => (name_of(&it[1]).ok_or(6)?, None),
                    Node::List(sig) => {
                        if sig.is_empty() {
                            return Err(6);
                        }
                        let nm = name_of(&sig[0]).ok_or(6)?;
                        let mut ps: Vec<&'a str> = Vec::new();
                        for x in &sig[1..] {
                            let s = name_of(x).ok_or(6)?;
                            if ps.contains(&s) {
                                return Err(6);
                            }
                            ps.push(s);
                        }
                        (nm, Some(ps))
                    }
                    _ => return Err(6),
                };
                if !top {
                    return Err(6);
                }
                let v = match params {
                    None => self.eval(&it[2], env, false)?,
                    Some(ps) => Val::Lam(Rc::new(Lam { params: ps, body: &it[2], env: env.clone() })),
                };
                self.g.insert(name, v);
                Ok(Val::Int(0))
            }
            "lambda" => {
                if it.len() != 3 {
                    return Err(6);
                }
                let ps = names(&it[1]).ok_or(6)?;
                Ok(Val::Lam(Rc::new(Lam { params: ps, body: &it[2], env: env.clone() })))
            }
            "if" => {
                if it.len() != 4 {
                    return Err(6);
                }
                match self.eval(&it[1], env, false)? {
                    Val::Int(c) => {
                        if c != 0 {
                            self.eval(&it[2], env, false)
                        } else {
                            self.eval(&it[3], env, false)
                        }
                    }
                    _ => Err(2),
                }
            }
            "let" => {
                if it.len() != 3 {
                    return Err(6);
                }
                let binds = if let Node::List(b) = &it[1] { b } else { return Err(6) };
                let mut ns: Vec<&'a str> = Vec::new();
                let mut es: Vec<&'a Node> = Vec::new();
                for b in binds {
                    if let Node::List(p) = b {
                        if p.len() != 2 {
                            return Err(6);
                        }
                        let s = name_of(&p[0]).ok_or(6)?;
                        if ns.contains(&s) {
                            return Err(6);
                        }
                        ns.push(s);
                        es.push(&p[1]);
                    } else {
                        return Err(6);
                    }
                }
                let mut vars = Vec::with_capacity(ns.len());
                for (k, e) in ns.into_iter().zip(es) {
                    let v = self.eval(e, env, false)?;
                    vars.push((k, v));
                }
                let ne = Some(Rc::new(Scope { vars, parent: env.clone() }));
                self.eval(&it[2], &ne, false)
            }
            _ => {
                // begin
                if it.len() < 2 {
                    return Err(6);
                }
                let mut last = Val::Int(0);
                for e in &it[1..] {
                    last = self.eval(e, env, false)?;
                }
                Ok(last)
            }
        }
    }

    fn apply(&mut self, f: Val<'a>, args: Vec<Val<'a>>) -> Result<Val<'a>, i64> {
        match f {
            Val::Int(_) => Err(2),
            Val::Lam(l) => {
                if args.len() != l.params.len() {
                    return Err(3);
                }
                if self.depth >= 100 {
                    return Err(7);
                }
                if self.calls >= 2000 {
                    return Err(8);
                }
                self.calls += 1;
                self.depth += 1;
                let vars: Vec<(&'a str, Val<'a>)> = l.params.iter().cloned().zip(args).collect();
                let ne = Some(Rc::new(Scope { vars, parent: l.env.clone() }));
                let r = self.eval(l.body, &ne, false);
                self.depth -= 1;
                r
            }
            Val::Bi(b) => {
                let ok = match b {
                    1 => args.len() == 1 || args.len() == 2,
                    7 => args.len() == 1,
                    _ => args.len() == 2,
                };
                if !ok {
                    return Err(3);
                }
                let mut xs = Vec::with_capacity(args.len());
                for a in &args {
                    if let Val::Int(x) = a {
                        xs.push(*x);
                    } else {
                        return Err(2);
                    }
                }
                let r = match b {
                    0 => xs[0].checked_add(xs[1]).ok_or(5)?,
                    1 => {
                        if xs.len() == 1 {
                            xs[0].checked_neg().ok_or(5)?
                        } else {
                            xs[0].checked_sub(xs[1]).ok_or(5)?
                        }
                    }
                    2 => xs[0].checked_mul(xs[1]).ok_or(5)?,
                    3 => {
                        if xs[1] == 0 {
                            return Err(4);
                        }
                        xs[0].checked_div(xs[1]).ok_or(5)?
                    }
                    4 => {
                        if xs[1] == 0 {
                            return Err(4);
                        }
                        xs[0].checked_rem(xs[1]).unwrap_or(0)
                    }
                    5 => (xs[0] < xs[1]) as i64,
                    6 => (xs[0] == xs[1]) as i64,
                    _ => {
                        if self.out.len() >= 30 {
                            return Err(9);
                        }
                        self.out.push(xs[0]);
                        xs[0]
                    }
                };
                Ok(Val::Int(r))
            }
        }
    }
}

fn run(src: &[u8]) -> Vec<i64> {
    let prog = match parse(src) {
        Ok(p) => p,
        Err(p) => return vec![-1, p as i64],
    };
    let mut it = It { g: HashMap::new(), out: Vec::new(), depth: 0, calls: 0 };
    for (i, nm) in ["+", "-", "*", "/", "mod", "<", "=", "print"].iter().enumerate() {
        it.g.insert(*nm, Val::Bi(i as u8));
    }
    let mut code = 0;
    for f in &prog {
        if let Err(e) = it.eval(f, &None, true) {
            code = e;
            break;
        }
    }
    let mut r = vec![code];
    r.extend(it.out.iter());
    r
}

pub fn lisp_eval(src: &[i64]) -> Vec<i64> {
    let bytes: Vec<u8> = src.iter().map(|&c| c as u8).collect();
    let b2 = bytes.clone();
    match std::thread::Builder::new()
        .stack_size(512 << 20)
        .spawn(move || run(&bytes))
    {
        Ok(h) => match h.join() {
            Ok(r) => r,
            Err(_) => run(&b2),
        },
        Err(_) => run(&b2),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn e(s: &str) -> Vec<i64> {
        lisp_eval(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    #[test]
    fn basics() {
        assert_eq!(e(""), vec![0]);
        assert_eq!(e("(print (+ 1 2))"), vec![0, 3]);
        assert_eq!(e("(define (f n) (if (< n 2) n (+ (f (- n 1)) (f (- n 2))))) (print (f 10))"), vec![0, 55]);
        assert_eq!(e("(define (f n) (f n)) (f 1)"), vec![7]);
        assert_eq!(e("(define (h n) (if (< n 1) 0 (+ (h (- n 1)) (h (- n 1))))) (h 11)"), vec![8]);
        assert_eq!(e(")"), vec![-1, 0]);
        assert_eq!(e("("), vec![-1, 1]);
        assert_eq!(e("(a #)"), vec![-1, 3]);
        assert_eq!(e("(a A)"), vec![-1, 3]);
        assert_eq!(e("10000000000000"), vec![-1, 0]);
        assert_eq!(e(" -1000000000001"), vec![-1, 1]);
        assert_eq!(e("99999999999999999999999999"), vec![-1, 0]);
        assert_eq!(e("1000000000000 -1000000000000 - --5 5a"), vec![1]);
        assert_eq!(e("(print 1000000000000)"), vec![0, 1000000000000]);
        assert_eq!(e("(print 1) (undefined)"), vec![1, 1]);
        assert_eq!(e("(/ 5 0)"), vec![4]);
        assert_eq!(e("(mod 5 0)"), vec![4]);
        assert_eq!(e("(define mx (+ (* 3037000499 3037000499) 5928526806)) (define mn (- (- 0 mx) 1)) (print mx) (- mn 1)"), vec![5, 9223372036854775807]);
        assert_eq!(e("(define mx (+ (* 3037000499 3037000499) 5928526806)) (define mn (- (- 0 mx) 1)) (print (mod mn -1))"), vec![0, 0]);
        assert_eq!(e("(define mx (+ (* 3037000499 3037000499) 5928526806)) (define mn (- (- 0 mx) 1)) (/ mn -1)"), vec![5]);
        assert_eq!(e("(define mx (+ (* 3037000499 3037000499) 5928526806)) (define mn (- (- 0 mx) 1)) (+ (- mn) 0)"), vec![5]);
        assert_eq!(e("(print (mod -7 2)) (print (/ -7 2))"), vec![0, -1, -3]);
        assert_eq!(e("(let ((x 1) (y 2)) (print (+ x y)))"), vec![0, 3]);
        assert_eq!(e("(let () (print 4))"), vec![0, 4]);
        assert_eq!(e("(print define)"), vec![6]);
        assert_eq!(e("()"), vec![6]);
        assert_eq!(e("(begin)"), vec![6]);
        assert_eq!(e("(begin (print 1) (define x 1))"), vec![6, 1]);
        assert_eq!(e("(define (mk a) (lambda (b) (+ a b))) (print ((mk 3) 4))"), vec![0, 7]);
        assert_eq!(e("(print print)"), vec![2]);
        assert_eq!(e("(+ 1)"), vec![3]);
        assert_eq!(e("(+ 1 print)"), vec![2]);
        assert_eq!(e("(1 (print 5))"), vec![2, 5]);
        assert_eq!(e("(if print 1 2)"), vec![2]);
        assert_eq!(e("(if 1 2)"), vec![6]);
        assert_eq!(e("(lambda (x x) 1)"), vec![6]);
        assert_eq!(e("(print 1);comment (\n(print 2)"), vec![0, 1, 2]);
        assert_eq!(e("a;b"), vec![1]);
        assert_eq!(e("(define x 5) (define (g) x) (define x 6) (print (g))"), vec![0, 6]);
        assert_eq!(e("(define (f) (print 1)) (f 2)"), vec![3]);
        assert_eq!(e("(define (f x) x) (print (- 3)) (print (f (* 2 3)))"), vec![0, -3, 6]);
        let mut s = String::new();
        for i in 0..31 { s.push_str(&format!("(print {})", i)); }
        let mut want = vec![9];
        want.extend(0..30);
        assert_eq!(e(&s), want);
        // deep nesting
        let mut s = String::new();
        for _ in 0..100 { s.push_str("(+ 1 "); }
        s.push('0');
        for _ in 0..100 { s.push(')'); }
        assert_eq!(e(&format!("(print {})", s)), vec![0, 100]);
    }
}
