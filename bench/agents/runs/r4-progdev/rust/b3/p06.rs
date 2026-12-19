use std::collections::HashMap;
use std::rc::Rc;

enum Node {
    Int(i64),
    Sym(String),
    List(Vec<Rc<Node>>),
}

#[derive(Clone)]
enum Val {
    Int(i64),
    Bi(u8),
    Lam(Rc<Lam>),
}

struct Lam {
    params: Vec<String>,
    body: Rc<Node>,
    env: Env,
}

type Env = Option<Rc<Frame>>;

struct Frame {
    vars: Vec<(String, Val)>,
    parent: Env,
}

fn sym_char(c: i64) -> bool {
    (97..=122).contains(&c)
        || (48..=57).contains(&c)
        || matches!(c, 43 | 45 | 42 | 47 | 60 | 62 | 61 | 63 | 33 | 95)
}

fn read(src: &[i64]) -> Result<Vec<Rc<Node>>, i64> {
    let n = src.len();
    let mut stack: Vec<Vec<Rc<Node>>> = vec![Vec::new()];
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
            stack.last_mut().unwrap().push(Rc::new(Node::List(l)));
            i += 1;
            continue;
        }
        let st = i;
        while i < n && !matches!(src[i], 32 | 10 | 59 | 40 | 41) {
            i += 1;
        }
        let tok = &src[st..i];
        let neg = tok[0] == 45;
        let digits = if neg { &tok[1..] } else { tok };
        let node = if !digits.is_empty() && digits.iter().all(|c| (48..=57).contains(c)) {
            let mut v: i64 = 0;
            for &d in digits {
                v = v * 10 + (d - 48);
                if v > 1_000_000_000_000 {
                    return Err(st as i64);
                }
            }
            Node::Int(if neg { -v } else { v })
        } else {
            if !tok.iter().all(|&c| sym_char(c)) {
                return Err(st as i64);
            }
            Node::Sym(tok.iter().map(|&c| c as u8 as char).collect())
        };
        stack.last_mut().unwrap().push(Rc::new(node));
    }
    if stack.len() > 1 {
        return Err(n as i64);
    }
    Ok(stack.pop().unwrap())
}

fn is_kw(s: &str) -> bool {
    matches!(s, "define" | "lambda" | "if" | "let" | "begin")
}

fn name_of(n: &Node) -> Option<String> {
    if let Node::Sym(s) = n {
        if !is_kw(s) {
            return Some(s.clone());
        }
    }
    None
}

fn distinct(v: &[String]) -> bool {
    for i in 0..v.len() {
        for j in 0..i {
            if v[i] == v[j] {
                return false;
            }
        }
    }
    true
}

fn names_of(ns: &[Rc<Node>]) -> Option<Vec<String>> {
    let mut out = Vec::new();
    for x in ns {
        out.push(name_of(x)?);
    }
    if distinct(&out) {
        Some(out)
    } else {
        None
    }
}

struct St {
    globals: HashMap<String, Val>,
    prints: Vec<i64>,
    depth: u32,
    calls: u32,
}

impl St {
    fn lookup(&self, s: &str, env: &Env) -> Result<Val, i64> {
        if is_kw(s) {
            return Err(6);
        }
        let mut cur = env.clone();
        while let Some(f) = cur {
            for (k, v) in &f.vars {
                if k == s {
                    return Ok(v.clone());
                }
            }
            cur = f.parent.clone();
        }
        match self.globals.get(s) {
            Some(v) => Ok(v.clone()),
            None => Err(1),
        }
    }

    fn eval(&mut self, node: &Rc<Node>, env: &Env, top: bool) -> Result<Val, i64> {
        match &**node {
            Node::Int(v) => Ok(Val::Int(*v)),
            Node::Sym(s) => self.lookup(s, env),
            Node::List(items) => {
                if items.is_empty() {
                    return Err(6);
                }
                if let Node::Sym(h) = &*items[0] {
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

    fn special(&mut self, h: &str, items: &[Rc<Node>], env: &Env, top: bool) -> Result<Val, i64> {
        match h {
            "define" => {
                if !top || items.len() != 3 {
                    return Err(6);
                }
                match &*items[1] {
                    Node::Sym(_) => {
                        let name = name_of(&items[1]).ok_or(6i64)?;
                        let v = self.eval(&items[2], env, false)?;
                        self.globals.insert(name, v);
                    }
                    Node::List(l) => {
                        if l.is_empty() {
                            return Err(6);
                        }
                        let name = name_of(&l[0]).ok_or(6i64)?;
                        let params = names_of(&l[1..]).ok_or(6i64)?;
                        let v = Val::Lam(Rc::new(Lam { params, body: items[2].clone(), env: env.clone() }));
                        self.globals.insert(name, v);
                    }
                    Node::Int(_) => return Err(6),
                }
                Ok(Val::Int(0))
            }
            "lambda" => {
                if items.len() != 3 {
                    return Err(6);
                }
                let params = match &*items[1] {
                    Node::List(l) => names_of(l).ok_or(6i64)?,
                    _ => return Err(6),
                };
                Ok(Val::Lam(Rc::new(Lam { params, body: items[2].clone(), env: env.clone() })))
            }
            "if" => {
                if items.len() != 4 {
                    return Err(6);
                }
                match self.eval(&items[1], env, false)? {
                    Val::Int(c) => {
                        if c != 0 {
                            self.eval(&items[2], env, false)
                        } else {
                            self.eval(&items[3], env, false)
                        }
                    }
                    _ => Err(2),
                }
            }
            "let" => {
                if items.len() != 3 {
                    return Err(6);
                }
                let binds = match &*items[1] {
                    Node::List(l) => l,
                    _ => return Err(6),
                };
                let mut names = Vec::new();
                let mut exprs = Vec::new();
                for b in binds {
                    match &**b {
                        Node::List(p) if p.len() == 2 => {
                            names.push(name_of(&p[0]).ok_or(6i64)?);
                            exprs.push(p[1].clone());
                        }
                        _ => return Err(6),
                    }
                }
                if !distinct(&names) {
                    return Err(6);
                }
                let mut vars = Vec::with_capacity(names.len());
                for (nm, e) in names.into_iter().zip(exprs.iter()) {
                    let v = self.eval(e, env, false)?;
                    vars.push((nm, v));
                }
                let ne: Env = Some(Rc::new(Frame { vars, parent: env.clone() }));
                self.eval(&items[2], &ne, false)
            }
            _ => {
                // begin
                if items.len() < 2 {
                    return Err(6);
                }
                let mut last = Val::Int(0);
                for e in &items[1..] {
                    last = self.eval(e, env, false)?;
                }
                Ok(last)
            }
        }
    }

    fn apply(&mut self, f: Val, args: Vec<Val>) -> Result<Val, i64> {
        match f {
            Val::Int(_) => Err(2),
            Val::Bi(id) => {
                let ok = match id {
                    1 => args.len() == 1 || args.len() == 2,
                    7 => args.len() == 1,
                    _ => args.len() == 2,
                };
                if !ok {
                    return Err(3);
                }
                let mut xs = Vec::with_capacity(args.len());
                for a in &args {
                    match a {
                        Val::Int(x) => xs.push(*x),
                        _ => return Err(2),
                    }
                }
                let r = match id {
                    0 => xs[0].checked_add(xs[1]).ok_or(5i64)?,
                    1 => {
                        if xs.len() == 1 {
                            xs[0].checked_neg().ok_or(5i64)?
                        } else {
                            xs[0].checked_sub(xs[1]).ok_or(5i64)?
                        }
                    }
                    2 => xs[0].checked_mul(xs[1]).ok_or(5i64)?,
                    3 => {
                        if xs[1] == 0 {
                            return Err(4);
                        }
                        xs[0].checked_div(xs[1]).ok_or(5i64)?
                    }
                    4 => {
                        if xs[1] == 0 {
                            return Err(4);
                        }
                        xs[0].wrapping_rem(xs[1])
                    }
                    5 => (xs[0] < xs[1]) as i64,
                    6 => (xs[0] == xs[1]) as i64,
                    _ => {
                        if self.prints.len() >= 30 {
                            return Err(9);
                        }
                        self.prints.push(xs[0]);
                        xs[0]
                    }
                };
                Ok(Val::Int(r))
            }
            Val::Lam(l) => {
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
                let vars: Vec<(String, Val)> = l.params.iter().cloned().zip(args).collect();
                let ne: Env = Some(Rc::new(Frame { vars, parent: l.env.clone() }));
                let r = self.eval(&l.body, &ne, false);
                self.depth -= 1;
                r
            }
        }
    }
}

fn run(src: Vec<i64>) -> Vec<i64> {
    let forms = match read(&src) {
        Ok(f) => f,
        Err(p) => return vec![-1, p],
    };
    let mut globals = HashMap::new();
    for (i, nm) in ["+", "-", "*", "/", "mod", "<", "=", "print"].iter().enumerate() {
        globals.insert(nm.to_string(), Val::Bi(i as u8));
    }
    let mut st = St { globals, prints: Vec::new(), depth: 0, calls: 0 };
    let mut code = 0i64;
    for f in &forms {
        if let Err(c) = st.eval(f, &None, true) {
            code = c;
            break;
        }
    }
    let mut res = vec![code];
    res.extend_from_slice(&st.prints);
    res
}

pub fn lisp_eval(src: &[i64]) -> Vec<i64> {
    let v = src.to_vec();
    let h = std::thread::Builder::new()
        .stack_size(256 * 1024 * 1024)
        .spawn(move || run(v));
    match h {
        Ok(h) => h.join().unwrap(),
        Err(_) => run(src.to_vec()),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn e(s: &str) -> Vec<i64> {
        lisp_eval(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    #[test]
    fn t() {
        assert_eq!(e(""), vec![0]);
        assert_eq!(e("(print (+ 1 2))"), vec![0, 3]);
        assert_eq!(e("(define (f n) (if (< n 1) 0 (+ n (f (- n 1))))) (print (f 10))"), vec![0, 55]);
        assert_eq!(e("(print 1) (print x)"), vec![1, 1]);
        assert_eq!(e(")"), vec![-1, 0]);
        assert_eq!(e("(a"), vec![-1, 2]);
        assert_eq!(e("(a ))"), vec![-1, 4]);
        assert_eq!(e("(print 1000000000001)"), vec![-1, 7]);
        assert_eq!(e("(print -1000000000000)"), vec![0, -1000000000000]);
        assert_eq!(e("(print 00000000000000000000001000000000000)"), vec![0, 1000000000000]);
        assert_eq!(e("(define (f n) (f n)) (f 1)"), vec![7]);
        assert_eq!(e("(define (fib n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2))))) (print (fib 10)) (print (fib 20))"), vec![8, 55]);
        assert_eq!(e("(define b 1000000000000) (print (* b (* b b)))"), vec![5]);
        assert_eq!(e("(print (/ -7 2)) (print (mod -7 2))"), vec![0, -3, -1]);
        assert_eq!(e("(print (/ 1 0))"), vec![4]);
        assert_eq!(e("(begin)"), vec![6]);
        assert_eq!(e("(if 1 2)"), vec![6]);
        assert_eq!(e("()"), vec![6]);
        assert_eq!(e("(foo)"), vec![1]);
        assert_eq!(e("(1 2)"), vec![2]);
        assert_eq!(e("((lambda (x) x))"), vec![3]);
        assert_eq!(e("(print (let ((x 2) (y 3)) (* x y)))"), vec![0, 6]);
        assert_eq!(e("(begin (define x 1))"), vec![6]);
        assert_eq!(e("(print print)"), vec![2]);
        assert_eq!(e("(print (if print 1 2))"), vec![2]);
        assert_eq!(e("(+ 1)"), vec![3]);
        assert_eq!(e("(+ 1 print)"), vec![2]);
        assert_eq!(e("(print (- 5))"), vec![0, -5]);
        assert_eq!(e("(print 1) ; (print 2)\n(print 3)"), vec![0, 1, 3]);
        assert_eq!(e("a#b"), vec![-1, 0]);
        assert_eq!(e("(print A)"), vec![-1, 7]);
        assert_eq!(e("(define (mk a) (lambda (b) (+ a b))) (define add5 (mk 5)) (print (add5 3))"), vec![0, 8]);
        assert_eq!(e("(define (p n) (if (= n 0) 0 (begin (print n) (p (- n 1))))) (p 31)"),
            { let mut v = vec![9]; v.extend((2..=31).rev()); v });
        assert_eq!(e("(print -)"), vec![2]);
        assert_eq!(e("define"), vec![6]);
        assert_eq!(e("(lambda (x x) x)"), vec![6]);
        assert_eq!(e("(define m (- 0 1000000000000)) (define big (+ (* m 9223372) -36854775808)) (print (mod big -1)) (print (< big 0)) (/ big -1)"), vec![5, 0, 1]);
        assert_eq!(e("(define m (- 0 1000000000000)) (define big (+ (* m 9223372) -36854775808)) (- big)"), vec![5]);
        assert_eq!(e("(define m (- 0 1000000000000)) (define big (+ (* m 9223372) -36854775808)) (- big 1)"), vec![5]);
        assert_eq!(e("(print (mod 7 -2)) (print (/ 7 -2)) (mod 1 0)"), vec![4, 1, -3]);
        assert_eq!(e("(print (let ((x 1)) (let ((x 2) (y x)) (+ x y))))"), vec![0, 3]);
        assert_eq!(e("(let ((x 1) (x 2)) x)"), vec![6]);
        assert_eq!(e("(print 1)(print 2))"), vec![-1, 18]);
        assert_eq!(e("(define (f) 1) (print (f)) (define f 3) (f)"), vec![2, 1]);
        assert_eq!(e("(if (lambda () 1) 1 2)"), vec![2]);
        assert_eq!(e("(print (begin 1 2 3))"), vec![0, 3]);
        assert_eq!(e("(define if 3)"), vec![6]);
        assert_eq!(e("(print (if 0 (undefined) 9))"), vec![0, 9]);
        assert_eq!(e("(let ((x 1)) (define y 2))"), vec![6]);
        assert_eq!(e("(define x 5) (define (g) x) (define x 6) (print (g))"), vec![0, 6]);
        assert_eq!(e("(print (let () 4)) (print (let ((print 3)) print))"), vec![0, 4, 3]);
        assert_eq!(e("(define (k) (k)) (print 7) (k)"), vec![7, 7]);
        assert_eq!(e("(print -5a)"), vec![1]);
    }
}
