use std::collections::HashMap;
use std::rc::Rc;

pub fn lisp_eval(src: &[i64]) -> Vec<i64> {
    let owned: Vec<i64> = src.to_vec();
    // Run in a thread with a big stack: nested evaluation can be deep.
    let handle = std::thread::Builder::new()
        .stack_size(64 * 1024 * 1024)
        .spawn(move || lisp_run(&owned))
        .expect("spawn");
    handle.join().expect("join")
}

enum Node {
    Int(i64),
    Sym(Rc<str>),
    List(Vec<Rc<Node>>),
}

#[derive(Clone)]
enum Val {
    Int(i64),
    Builtin(u8),
    Lambda(Rc<Lam>),
}

struct Lam {
    params: Vec<Rc<str>>,
    body: Rc<Node>,
    env: Env,
}

struct Scope {
    vars: Vec<(Rc<str>, Val)>,
    parent: Env,
}

type Env = Option<Rc<Scope>>;

fn is_kw(s: &str) -> bool {
    matches!(s, "define" | "lambda" | "if" | "let" | "begin")
}

fn sym_char(c: i64) -> bool {
    (97..=122).contains(&c)
        || (48..=57).contains(&c)
        || matches!(c, 43 | 45 | 42 | 47 | 60 | 62 | 61 | 63 | 33 | 95)
}

fn parse_token(tok: &[i64]) -> Option<Node> {
    let (neg, rest) = if tok[0] == 45 { (true, &tok[1..]) } else { (false, tok) };
    if !rest.is_empty() && rest.iter().all(|&c| (48..=57).contains(&c)) {
        let mut v: i64 = 0;
        for &c in rest {
            v = v * 10 + (c - 48);
            if v > 1_000_000_000_000 {
                return None;
            }
        }
        return Some(Node::Int(if neg { -v } else { v }));
    }
    if tok.iter().all(|&c| sym_char(c)) {
        let s: String = tok.iter().map(|&c| c as u8 as char).collect();
        return Some(Node::Sym(Rc::from(s.as_str())));
    }
    None
}

fn parse(src: &[i64]) -> Result<Vec<Rc<Node>>, i64> {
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
            let items = stack.pop().unwrap();
            stack.last_mut().unwrap().push(Rc::new(Node::List(items)));
            i += 1;
            continue;
        }
        let start = i;
        while i < n && !matches!(src[i], 32 | 10 | 59 | 40 | 41) {
            i += 1;
        }
        match parse_token(&src[start..i]) {
            Some(node) => stack.last_mut().unwrap().push(Rc::new(node)),
            None => return Err(start as i64),
        }
    }
    if stack.len() > 1 {
        return Err(n as i64);
    }
    Ok(stack.pop().unwrap())
}

struct Interp {
    globals: HashMap<Rc<str>, Val>,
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

/// A non-keyword symbol name, or None.
fn name_of(n: &Node) -> Option<Rc<str>> {
    match n {
        Node::Sym(s) if !is_kw(s) => Some(s.clone()),
        _ => None,
    }
}

/// A list of distinct non-keyword names, or None.
fn param_list(n: &Node) -> Option<Vec<Rc<str>>> {
    match n {
        Node::List(items) => {
            let mut out: Vec<Rc<str>> = Vec::new();
            for it in items {
                let s = name_of(it)?;
                if out.iter().any(|o| **o == *s) {
                    return None;
                }
                out.push(s);
            }
            Some(out)
        }
        _ => None,
    }
}

impl Interp {
    fn lookup(&self, s: &Rc<str>, env: &Env) -> Result<Val, i64> {
        let mut cur = env.clone();
        while let Some(sc) = cur {
            for (k, v) in &sc.vars {
                if **k == **s {
                    return Ok(v.clone());
                }
            }
            cur = sc.parent.clone();
        }
        match self.globals.get(s) {
            Some(v) => Ok(v.clone()),
            None => Err(1),
        }
    }

    fn eval(&mut self, node: &Rc<Node>, env: &Env, top: bool) -> Result<Val, i64> {
        match &**node {
            Node::Int(v) => Ok(Val::Int(*v)),
            Node::Sym(s) => {
                if is_kw(s) {
                    return Err(6);
                }
                self.lookup(s, env)
            }
            Node::List(items) => {
                if items.is_empty() {
                    return Err(6);
                }
                if let Node::Sym(s) = &*items[0] {
                    if is_kw(s) {
                        return self.special(s, items, env, top);
                    }
                }
                self.call(items, env)
            }
        }
    }

    fn special(&mut self, kw: &str, items: &[Rc<Node>], env: &Env, top: bool) -> Result<Val, i64> {
        match kw {
            "define" => {
                if !top || items.len() != 3 {
                    return Err(6);
                }
                match &*items[1] {
                    Node::Sym(_) => {
                        let name = name_of(&items[1]).ok_or(6)?;
                        let v = self.eval(&items[2], env, false)?;
                        self.globals.insert(name, v);
                        Ok(Val::Int(0))
                    }
                    Node::List(sig) => {
                        if sig.is_empty() {
                            return Err(6);
                        }
                        let name = name_of(&sig[0]).ok_or(6)?;
                        let mut params: Vec<Rc<str>> = Vec::new();
                        for it in &sig[1..] {
                            let p = name_of(it).ok_or(6)?;
                            if params.iter().any(|o| **o == *p) {
                                return Err(6);
                            }
                            params.push(p);
                        }
                        let lam = Val::Lambda(Rc::new(Lam {
                            params,
                            body: items[2].clone(),
                            env: env.clone(),
                        }));
                        self.globals.insert(name, lam);
                        Ok(Val::Int(0))
                    }
                    _ => Err(6),
                }
            }
            "lambda" => {
                if items.len() != 3 {
                    return Err(6);
                }
                let params = param_list(&items[1]).ok_or(6)?;
                Ok(Val::Lambda(Rc::new(Lam {
                    params,
                    body: items[2].clone(),
                    env: env.clone(),
                })))
            }
            "if" => {
                if items.len() != 4 {
                    return Err(6);
                }
                let c = self.eval(&items[1], env, false)?;
                match c {
                    Val::Int(0) => self.eval(&items[3], env, false),
                    Val::Int(_) => self.eval(&items[2], env, false),
                    _ => Err(2),
                }
            }
            "let" => {
                if items.len() != 3 {
                    return Err(6);
                }
                let binds = match &*items[1] {
                    Node::List(b) => b,
                    _ => return Err(6),
                };
                let mut names: Vec<Rc<str>> = Vec::new();
                let mut exprs: Vec<Rc<Node>> = Vec::new();
                for b in binds {
                    match &**b {
                        Node::List(pair) if pair.len() == 2 => {
                            let nm = name_of(&pair[0]).ok_or(6)?;
                            if names.iter().any(|o| **o == *nm) {
                                return Err(6);
                            }
                            names.push(nm);
                            exprs.push(pair[1].clone());
                        }
                        _ => return Err(6),
                    }
                }
                let mut vars: Vec<(Rc<str>, Val)> = Vec::new();
                for (nm, e) in names.into_iter().zip(exprs.iter()) {
                    let v = self.eval(e, env, false)?;
                    vars.push((nm, v));
                }
                let new_env: Env = Some(Rc::new(Scope { vars, parent: env.clone() }));
                self.eval(&items[2], &new_env, false)
            }
            "begin" => {
                if items.len() < 2 {
                    return Err(6);
                }
                let mut last = Val::Int(0);
                for e in &items[1..] {
                    last = self.eval(e, env, false)?;
                }
                Ok(last)
            }
            _ => Err(6),
        }
    }

    fn call(&mut self, items: &[Rc<Node>], env: &Env) -> Result<Val, i64> {
        let f = self.eval(&items[0], env, false)?;
        let mut args: Vec<Val> = Vec::with_capacity(items.len() - 1);
        for a in &items[1..] {
            args.push(self.eval(a, env, false)?);
        }
        match f {
            Val::Int(_) => Err(2),
            Val::Builtin(b) => self.builtin(b, &args),
            Val::Lambda(lam) => {
                if args.len() != lam.params.len() {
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
                let vars: Vec<(Rc<str>, Val)> = lam.params.iter().cloned().zip(args.into_iter()).collect();
                let new_env: Env = Some(Rc::new(Scope { vars, parent: lam.env.clone() }));
                let r = self.eval(&lam.body, &new_env, false);
                self.depth -= 1;
                r
            }
        }
    }

    fn builtin(&mut self, b: u8, args: &[Val]) -> Result<Val, i64> {
        let arity_ok = match b {
            B_PRINT => args.len() == 1,
            B_SUB => args.len() == 1 || args.len() == 2,
            _ => args.len() == 2,
        };
        if !arity_ok {
            return Err(3);
        }
        let mut xs: Vec<i64> = Vec::with_capacity(args.len());
        for a in args {
            match a {
                Val::Int(v) => xs.push(*v),
                _ => return Err(2),
            }
        }
        let r = match b {
            B_ADD => xs[0].checked_add(xs[1]).ok_or(5)?,
            B_SUB => {
                if xs.len() == 1 {
                    xs[0].checked_neg().ok_or(5)?
                } else {
                    xs[0].checked_sub(xs[1]).ok_or(5)?
                }
            }
            B_MUL => xs[0].checked_mul(xs[1]).ok_or(5)?,
            B_DIV => {
                if xs[1] == 0 {
                    return Err(4);
                }
                xs[0].checked_div(xs[1]).ok_or(5)?
            }
            B_MOD => {
                if xs[1] == 0 {
                    return Err(4);
                }
                xs[0].checked_rem(xs[1]).unwrap_or(0)
            }
            B_LT => (xs[0] < xs[1]) as i64,
            B_EQ => (xs[0] == xs[1]) as i64,
            B_PRINT => {
                if self.printed.len() >= 30 {
                    return Err(9);
                }
                self.printed.push(xs[0]);
                xs[0]
            }
            _ => return Err(2),
        };
        Ok(Val::Int(r))
    }
}

fn lisp_run(src: &[i64]) -> Vec<i64> {
    let forms = match parse(src) {
        Ok(f) => f,
        Err(p) => return vec![-1, p],
    };
    let mut it = Interp { globals: HashMap::new(), printed: Vec::new(), depth: 0, calls: 0 };
    let builtins: [(&str, u8); 8] = [
        ("+", B_ADD),
        ("-", B_SUB),
        ("*", B_MUL),
        ("/", B_DIV),
        ("mod", B_MOD),
        ("<", B_LT),
        ("=", B_EQ),
        ("print", B_PRINT),
    ];
    for (n, b) in builtins.iter() {
        it.globals.insert(Rc::from(*n), Val::Builtin(*b));
    }
    let mut code = 0i64;
    for f in &forms {
        if let Err(e) = it.eval(f, &None, true) {
            code = e;
            break;
        }
    }
    let mut out = vec![code];
    out.extend_from_slice(&it.printed);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    fn run(s: &str) -> Vec<i64> {
        let v: Vec<i64> = s.bytes().map(|b| b as i64).collect();
        lisp_eval(&v)
    }

    #[test]
    fn syntax() {
        assert_eq!(run(""), vec![0]);
        assert_eq!(run(")"), vec![-1, 0]);
        assert_eq!(run("("), vec![-1, 1]);
        assert_eq!(run("(a B)"), vec![-1, 3]);
        assert_eq!(run("1000000000001"), vec![-1, 0]);
        assert_eq!(run("-1000000000000 (print -1000000000000)"), vec![0, -1000000000000]);
        assert_eq!(run("(print 00000000000000000000000000000007)"), vec![0, 7]);
        assert_eq!(run("(print -0)"), vec![0, 0]);
        assert_eq!(run("; hi ) \n (print 1) ; (\n"), vec![0, 1]);
        assert_eq!(run("(print 1)) (a.b"), vec![-1, 9]);
        assert_eq!(run("( (a.b"), vec![-1, 3]);
        assert_eq!(run("(print 1)(print 2"), vec![-1, 17]);
        assert_eq!(run("(print -)"), vec![2]);
        assert_eq!(run("(print (- 1a))"), vec![1]);
    }

    #[test]
    fn eval_basic() {
        assert_eq!(run("(print (+ 1 2))"), vec![0, 3]);
        assert_eq!(run("(print (- 5)) (print (/ -7 2)) (print (mod -7 2)) (print (mod 7 -2))"), vec![0, -5, -3, -1, 1]);
        assert_eq!(run("(print 1) (foo)"), vec![1, 1]);
        assert_eq!(run("(begin (define x 1))"), vec![6]);
        assert_eq!(run("(define x 5) (print x)"), vec![0, 5]);
        assert_eq!(run("(print (* 1000000000000 1000000000000))"), vec![0, 1000000000000000000i64 * 1]
            .iter().map(|_| 0).collect::<Vec<_>>().into_iter().take(0).chain(vec![5]).collect::<Vec<_>>());
        assert_eq!(run("(print (/ 1 0))"), vec![4]);
        assert_eq!(run("(print (mod 1 0))"), vec![4]);
        assert_eq!(run("()"), vec![6]);
        assert_eq!(run("(print if)"), vec![6]);
        assert_eq!(run("(if 1 2)"), vec![6]);
        assert_eq!(run("(print (if print 1 2))"), vec![2]);
        assert_eq!(run("(5 (print 1))"), vec![2, 1]);
        assert_eq!(run("(print 1 2)"), vec![3]);
        assert_eq!(run("(print print)"), vec![2]);
        assert_eq!(run("(+ print 1 2)"), vec![3]);
        assert_eq!(run("(lambda (x x) 1)"), vec![6]);
        assert_eq!(run("(lambda (x) 1 2)"), vec![6]);
        assert_eq!(run("(lambda x 1)"), vec![6]);
        assert_eq!(run("(print ((lambda () 7)))"), vec![0, 7]);
        assert_eq!(run("(define (adder n) (lambda (x) (+ x n))) (print ((adder 3) 4))"), vec![0, 7]);
        assert_eq!(run("(let ((x 1) (y 2)) (print (+ x y)))"), vec![0, 3]);
        assert_eq!(run("(let ((x 1)) (let ((x 2) (y x)) (print y)))"), vec![0, 1]);
        assert_eq!(run("(let ((x 1) (x 2)) x)"), vec![6]);
        assert_eq!(run("(let () (print 9))"), vec![0, 9]);
        assert_eq!(run("(begin)"), vec![6]);
        assert_eq!(run("(print (begin (print 1) 2))"), vec![0, 1, 2]);
        assert_eq!(run("(define (f) (define y 1)) (print 3) (f)"), vec![6, 3]);
        assert_eq!(run("(if 0 (define y 1) (print 2))"), vec![0, 2]);
        assert_eq!(run("(define if 3)"), vec![6]);
        assert_eq!(run("(define + -) (print (+ 5 3))"), vec![0, 2]);
        assert_eq!(run("(define (f x) (+ x y)) (define y 10) (print (f 1))"), vec![0, 11]);
        assert_eq!(run("((lambda (x) x))"), vec![3]);
        assert_eq!(run("(print (- (* -1000000000000 9223372) 36854775808))"), vec![0, i64::MIN]);
    }

    #[test]
    fn limits() {
        let fib = "(define (f n) (if (< n 2) n (+ (f (- n 1)) (f (- n 2))))) (print (f 10))";
        assert_eq!(run(fib), vec![0, 55]);
        let d = "(define (f n) (if (= n 0) 0 (+ 1 (f (- n 1)))))";
        assert_eq!(run(&format!("{} (print (f 99))", d)), vec![0, 99]);
        assert_eq!(run(&format!("{} (print (f 100))", d)), vec![7]);
        let r = "(define (r n) (if (= n 0) 0 (+ (r (- n 1)) (r (- n 1)))))";
        assert_eq!(run(&format!("{} (print (r 9))", r)), vec![0, 0]);
        assert_eq!(run(&format!("{} (print (r 10))", r)), vec![8]);
        let p = "(define (p n) (if (= n 0) 0 (begin (print n) (p (- n 1))))) (p 31)";
        let mut exp = vec![9];
        for k in (2..=31).rev() {
            exp.push(k);
        }
        assert_eq!(run(p), exp);
        let mn = "(define m (- (* -1000000000000 9223372) 36854775808)) (print (/ m -1))";
        assert_eq!(run(mn), vec![5]);
        assert_eq!(run("(define m (- (* -1000000000000 9223372) 36854775808)) (print (mod m -1)) (- m)"), vec![5, 0]);
    }
}
