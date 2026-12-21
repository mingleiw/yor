use std::collections::HashMap;
use std::rc::Rc;

enum LNode {
    Int(i64),
    Sym(String),
    List(Vec<LNode>),
}

fn lisp_is_kw(s: &str) -> bool {
    matches!(s, "define" | "lambda" | "if" | "let" | "begin")
}

fn lisp_is_sep(c: i64) -> bool {
    c == 32 || c == 10 || c == 59 || c == 40 || c == 41
}

fn lisp_sym_char(c: i64) -> bool {
    (97..=122).contains(&c)
        || (48..=57).contains(&c)
        || matches!(c, 43 | 45 | 42 | 47 | 60 | 62 | 61 | 63 | 33 | 95)
}

fn lisp_parse(src: &[i64]) -> Result<Vec<LNode>, i64> {
    let mut stack: Vec<Vec<LNode>> = vec![Vec::new()];
    let n = src.len();
    let mut i = 0usize;
    while i < n {
        let c = src[i];
        if c == 32 || c == 10 {
            i += 1;
            continue;
        }
        if c == 59 {
            while i < n && src[i] != 10 {
                i += 1;
            }
            continue;
        }
        if c == 40 {
            stack.push(Vec::new());
            i += 1;
            continue;
        }
        if c == 41 {
            if stack.len() == 1 {
                return Err(i as i64);
            }
            let l = stack.pop().unwrap();
            stack.last_mut().unwrap().push(LNode::List(l));
            i += 1;
            continue;
        }
        let start = i;
        while i < n && !lisp_is_sep(src[i]) {
            i += 1;
        }
        let tok = &src[start..i];
        let neg = tok[0] == 45;
        let digits = if neg { &tok[1..] } else { tok };
        let node = if !digits.is_empty() && digits.iter().all(|d| (48..=57).contains(d)) {
            let cap: i128 = 10_000_000_000_000;
            let mut v: i128 = 0;
            for &d in digits {
                v = v * 10 + (d - 48) as i128;
                if v > cap {
                    v = cap;
                }
            }
            if v > 1_000_000_000_000 {
                return Err(start as i64);
            }
            LNode::Int(if neg { -(v as i64) } else { v as i64 })
        } else if tok.iter().all(|&d| lisp_sym_char(d)) {
            LNode::Sym(tok.iter().map(|&d| d as u8 as char).collect())
        } else {
            return Err(start as i64);
        };
        stack.last_mut().unwrap().push(node);
    }
    if stack.len() > 1 {
        return Err(n as i64);
    }
    Ok(stack.pop().unwrap())
}

#[derive(Clone)]
enum LVal<'a> {
    Int(i64),
    Bi(u8),
    Lam(Rc<LLam<'a>>),
}

struct LLam<'a> {
    params: Vec<&'a str>,
    body: &'a LNode,
    env: Option<Rc<LScope<'a>>>,
}

struct LScope<'a> {
    vars: Vec<(&'a str, LVal<'a>)>,
    parent: Option<Rc<LScope<'a>>>,
}

struct LInterp<'a> {
    global: HashMap<&'a str, LVal<'a>>,
    printed: Vec<i64>,
    depth: usize,
    calls: usize,
}

const B_ADD: u8 = 0;
const B_SUB: u8 = 1;
const B_MUL: u8 = 2;
const B_DIV: u8 = 3;
const B_MOD: u8 = 4;
const B_LT: u8 = 5;
const B_EQ: u8 = 6;
const B_PRINT: u8 = 7;

fn lisp_name<'a>(n: &'a LNode) -> Option<&'a str> {
    match n {
        LNode::Sym(s) if !lisp_is_kw(s) => Some(s.as_str()),
        _ => None,
    }
}

fn lisp_distinct(names: &[&str]) -> bool {
    for i in 0..names.len() {
        for j in 0..i {
            if names[i] == names[j] {
                return false;
            }
        }
    }
    true
}

fn lisp_params<'a>(items: &'a [LNode]) -> Option<Vec<&'a str>> {
    let mut v = Vec::new();
    for it in items {
        v.push(lisp_name(it)?);
    }
    if lisp_distinct(&v) {
        Some(v)
    } else {
        None
    }
}

impl<'a> LInterp<'a> {
    fn lookup(&self, s: &str, env: &Option<Rc<LScope<'a>>>) -> Option<LVal<'a>> {
        let mut cur = env.clone();
        while let Some(sc) = cur {
            for (k, v) in sc.vars.iter() {
                if *k == s {
                    return Some(v.clone());
                }
            }
            cur = sc.parent.clone();
        }
        self.global.get(s).cloned()
    }

    fn eval(&mut self, node: &'a LNode, env: &Option<Rc<LScope<'a>>>, top: bool) -> Result<LVal<'a>, i64> {
        match node {
            LNode::Int(v) => Ok(LVal::Int(*v)),
            LNode::Sym(s) => {
                if lisp_is_kw(s) {
                    return Err(6);
                }
                self.lookup(s, env).ok_or(1)
            }
            LNode::List(items) => {
                if items.is_empty() {
                    return Err(6);
                }
                if let LNode::Sym(h) = &items[0] {
                    if lisp_is_kw(h) {
                        return self.special(h.as_str(), items, env, top);
                    }
                }
                let f = self.eval(&items[0], env, false)?;
                let mut args = Vec::with_capacity(items.len() - 1);
                for a in &items[1..] {
                    args.push(self.eval(a, env, false)?);
                }
                match f {
                    LVal::Int(_) => Err(2),
                    LVal::Bi(b) => self.builtin(b, &args),
                    LVal::Lam(l) => {
                        if l.params.len() != args.len() {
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
                        let vars: Vec<(&'a str, LVal<'a>)> =
                            l.params.iter().cloned().zip(args.into_iter()).collect();
                        let scope = Some(Rc::new(LScope { vars, parent: l.env.clone() }));
                        let r = self.eval(l.body, &scope, false);
                        self.depth -= 1;
                        r
                    }
                }
            }
        }
    }

    fn special(&mut self, h: &str, items: &'a [LNode], env: &Option<Rc<LScope<'a>>>, top: bool) -> Result<LVal<'a>, i64> {
        match h {
            "define" => {
                if !top || items.len() != 3 {
                    return Err(6);
                }
                match &items[1] {
                    LNode::Sym(_) => {
                        let name = lisp_name(&items[1]).ok_or(6i64)?;
                        let v = self.eval(&items[2], env, false)?;
                        self.global.insert(name, v);
                        Ok(LVal::Int(0))
                    }
                    LNode::List(l) => {
                        if l.is_empty() {
                            return Err(6);
                        }
                        let name = lisp_name(&l[0]).ok_or(6i64)?;
                        let params = lisp_params(&l[1..]).ok_or(6i64)?;
                        let lam = LVal::Lam(Rc::new(LLam { params, body: &items[2], env: env.clone() }));
                        self.global.insert(name, lam);
                        Ok(LVal::Int(0))
                    }
                    _ => Err(6),
                }
            }
            "lambda" => {
                if items.len() != 3 {
                    return Err(6);
                }
                let params = match &items[1] {
                    LNode::List(l) => lisp_params(l).ok_or(6i64)?,
                    _ => return Err(6),
                };
                Ok(LVal::Lam(Rc::new(LLam { params, body: &items[2], env: env.clone() })))
            }
            "if" => {
                if items.len() != 4 {
                    return Err(6);
                }
                let c = self.eval(&items[1], env, false)?;
                match c {
                    LVal::Int(0) => self.eval(&items[3], env, false),
                    LVal::Int(_) => self.eval(&items[2], env, false),
                    _ => Err(2),
                }
            }
            "let" => {
                if items.len() != 3 {
                    return Err(6);
                }
                let binds = match &items[1] {
                    LNode::List(l) => l,
                    _ => return Err(6),
                };
                let mut names = Vec::new();
                for b in binds {
                    match b {
                        LNode::List(p) if p.len() == 2 => {
                            names.push(lisp_name(&p[0]).ok_or(6i64)?);
                        }
                        _ => return Err(6),
                    }
                }
                if !lisp_distinct(&names) {
                    return Err(6);
                }
                let mut vars = Vec::new();
                for (i, b) in binds.iter().enumerate() {
                    if let LNode::List(p) = b {
                        let v = self.eval(&p[1], env, false)?;
                        vars.push((names[i], v));
                    }
                }
                let scope = Some(Rc::new(LScope { vars, parent: env.clone() }));
                self.eval(&items[2], &scope, false)
            }
            "begin" => {
                if items.len() < 2 {
                    return Err(6);
                }
                let mut last = LVal::Int(0);
                for e in &items[1..] {
                    last = self.eval(e, env, false)?;
                }
                Ok(last)
            }
            _ => Err(6),
        }
    }

    fn builtin(&mut self, b: u8, args: &[LVal<'a>]) -> Result<LVal<'a>, i64> {
        let arity_ok = match b {
            B_SUB => args.len() == 1 || args.len() == 2,
            B_PRINT => args.len() == 1,
            _ => args.len() == 2,
        };
        if !arity_ok {
            return Err(3);
        }
        let mut xs = Vec::with_capacity(args.len());
        for a in args {
            match a {
                LVal::Int(v) => xs.push(*v),
                _ => return Err(2),
            }
        }
        let r = match b {
            B_ADD => xs[0].checked_add(xs[1]).ok_or(5i64)?,
            B_SUB => {
                if xs.len() == 1 {
                    xs[0].checked_neg().ok_or(5i64)?
                } else {
                    xs[0].checked_sub(xs[1]).ok_or(5i64)?
                }
            }
            B_MUL => xs[0].checked_mul(xs[1]).ok_or(5i64)?,
            B_DIV => {
                if xs[1] == 0 {
                    return Err(4);
                }
                xs[0].checked_div(xs[1]).ok_or(5i64)?
            }
            B_MOD => {
                if xs[1] == 0 {
                    return Err(4);
                }
                xs[0].checked_rem(xs[1]).unwrap_or(0)
            }
            B_LT => (xs[0] < xs[1]) as i64,
            B_EQ => (xs[0] == xs[1]) as i64,
            _ => {
                if self.printed.len() >= 30 {
                    return Err(9);
                }
                self.printed.push(xs[0]);
                xs[0]
            }
        };
        Ok(LVal::Int(r))
    }
}

fn lisp_run(src: &[i64]) -> Vec<i64> {
    let forms = match lisp_parse(src) {
        Ok(f) => f,
        Err(p) => return vec![-1, p],
    };
    let mut global: HashMap<&str, LVal> = HashMap::new();
    global.insert("+", LVal::Bi(B_ADD));
    global.insert("-", LVal::Bi(B_SUB));
    global.insert("*", LVal::Bi(B_MUL));
    global.insert("/", LVal::Bi(B_DIV));
    global.insert("mod", LVal::Bi(B_MOD));
    global.insert("<", LVal::Bi(B_LT));
    global.insert("=", LVal::Bi(B_EQ));
    global.insert("print", LVal::Bi(B_PRINT));
    let mut it = LInterp { global, printed: Vec::new(), depth: 0, calls: 0 };
    let mut code = 0i64;
    for f in &forms {
        if let Err(c) = it.eval(f, &None, true) {
            code = c;
            break;
        }
    }
    let mut out = vec![code];
    out.extend_from_slice(&it.printed);
    out
}

pub fn lisp_eval(src: &[i64]) -> Vec<i64> {
    let v = src.to_vec();
    match std::thread::Builder::new()
        .stack_size(256 << 20)
        .spawn(move || lisp_run(&v))
    {
        Ok(h) => h.join().unwrap(),
        Err(_) => lisp_run(src),
    }
}
