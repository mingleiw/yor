#[derive(Debug, Clone, Copy, PartialEq)]
enum Tok {
    Num(usize), // index into literal table
    Plus,
    Minus,
    Star,
    Slash,
    Pct,
    LParen,
    RParen,
}

enum Node {
    Lit(Option<i128>), // None = literal does not fit in i64
    Neg(Box<Node>),
    Bin(u8, Box<Node>, Box<Node>),
}

struct Parser {
    toks: Vec<Tok>,
    lits: Vec<Option<i128>>,
    pos: usize,
}

impl Parser {
    fn peek(&self) -> Option<Tok> {
        self.toks.get(self.pos).copied()
    }
    fn expr(&mut self) -> Option<Node> {
        let mut left = self.term()?;
        while let Some(t) = self.peek() {
            let op = match t {
                Tok::Plus => b'+',
                Tok::Minus => b'-',
                _ => break,
            };
            self.pos += 1;
            let right = self.term()?;
            left = Node::Bin(op, Box::new(left), Box::new(right));
        }
        Some(left)
    }
    fn term(&mut self) -> Option<Node> {
        let mut left = self.unary()?;
        while let Some(t) = self.peek() {
            let op = match t {
                Tok::Star => b'*',
                Tok::Slash => b'/',
                Tok::Pct => b'%',
                _ => break,
            };
            self.pos += 1;
            let right = self.unary()?;
            left = Node::Bin(op, Box::new(left), Box::new(right));
        }
        Some(left)
    }
    fn unary(&mut self) -> Option<Node> {
        match self.peek()? {
            Tok::Minus => {
                self.pos += 1;
                let inner = self.unary()?;
                Some(Node::Neg(Box::new(inner)))
            }
            _ => self.primary(),
        }
    }
    fn primary(&mut self) -> Option<Node> {
        match self.peek()? {
            Tok::Num(i) => {
                self.pos += 1;
                Some(Node::Lit(self.lits[i]))
            }
            Tok::LParen => {
                self.pos += 1;
                let e = self.expr()?;
                if self.peek() != Some(Tok::RParen) {
                    return None;
                }
                self.pos += 1;
                Some(e)
            }
            _ => None,
        }
    }
}

const MIN: i128 = i64::MIN as i128;
const MAX: i128 = i64::MAX as i128;

fn check(v: i128) -> Result<i128, i64> {
    if (MIN..=MAX).contains(&v) {
        Ok(v)
    } else {
        Err(3)
    }
}

fn eval(n: &Node) -> Result<i128, i64> {
    match n {
        Node::Lit(v) => match v {
            Some(x) => Ok(*x),
            None => Err(3),
        },
        Node::Neg(inner) => {
            let x = eval(inner)?;
            check(-x)
        }
        Node::Bin(op, l, r) => {
            let a = eval(l)?;
            let b = eval(r)?;
            match op {
                b'+' => check(a + b),
                b'-' => check(a - b),
                b'*' => check(a * b),
                b'/' | b'%' => {
                    if b == 0 {
                        return Err(2);
                    }
                    // operands are within i64, so the i128 quotient cannot overflow
                    let mut q = a / b;
                    if (a % b != 0) && ((a < 0) != (b < 0)) {
                        q -= 1;
                    }
                    if *op == b'/' {
                        check(q)
                    } else {
                        check(a - b * q)
                    }
                }
                _ => unreachable!(),
            }
        }
    }
}

fn tokenize(s: &[i64]) -> Option<(Vec<Tok>, Vec<Option<i128>>)> {
    let mut toks = Vec::new();
    let mut lits = Vec::new();
    let mut i = 0usize;
    while i < s.len() {
        let c = s[i];
        match c {
            32 => {
                i += 1;
            }
            48..=57 => {
                let mut v: Option<i128> = Some(0);
                while i < s.len() && (48..=57).contains(&s[i]) {
                    let d = (s[i] - 48) as i128;
                    v = v.and_then(|x| {
                        let y = x * 10 + d;
                        if y > MAX {
                            None
                        } else {
                            Some(y)
                        }
                    });
                    i += 1;
                }
                toks.push(Tok::Num(lits.len()));
                lits.push(v);
            }
            43 => {
                toks.push(Tok::Plus);
                i += 1;
            }
            45 => {
                toks.push(Tok::Minus);
                i += 1;
            }
            42 => {
                toks.push(Tok::Star);
                i += 1;
            }
            47 => {
                toks.push(Tok::Slash);
                i += 1;
            }
            37 => {
                toks.push(Tok::Pct);
                i += 1;
            }
            40 => {
                toks.push(Tok::LParen);
                i += 1;
            }
            41 => {
                toks.push(Tok::RParen);
                i += 1;
            }
            _ => return None,
        }
    }
    Some((toks, lits))
}

pub fn eval_expr(s: &[i64]) -> Vec<i64> {
    let (toks, lits) = match tokenize(s) {
        Some(x) => x,
        None => return vec![1, 0],
    };
    let mut p = Parser { toks, lits, pos: 0 };
    let tree = match p.expr() {
        Some(t) if p.pos == p.toks.len() => t,
        _ => return vec![1, 0],
    };
    match eval(&tree) {
        Ok(v) => vec![0, v as i64],
        Err(code) => vec![code, 0],
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn e(s: &str) -> Vec<i64> {
        eval_expr(&s.bytes().map(|x| x as i64).collect::<Vec<_>>())
    }
    #[test]
    fn t() {
        assert_eq!(e("1+2*3"), vec![0, 7]);
        assert_eq!(e(" 8-3-2 "), vec![0, 3]);
        assert_eq!(e("-2*3"), vec![0, -6]);
        assert_eq!(e("7/-2"), vec![0, -4]);
        assert_eq!(e("7%-2"), vec![0, -1]);
        assert_eq!(e("-7/2"), vec![0, -4]);
        assert_eq!(e("-7%2"), vec![0, 1]);
        assert_eq!(e("7%2"), vec![0, 1]);
        assert_eq!(e("6/-2"), vec![0, -3]);
        assert_eq!(e("6%-2"), vec![0, 0]);
        assert_eq!(e(""), vec![1, 0]);
        assert_eq!(e("   "), vec![1, 0]);
        assert_eq!(e("1 2"), vec![1, 0]);
        assert_eq!(e("+1"), vec![1, 0]);
        assert_eq!(e("1+"), vec![1, 0]);
        assert_eq!(e("(1"), vec![1, 0]);
        assert_eq!(e("1)"), vec![1, 0]);
        assert_eq!(e("()"), vec![1, 0]);
        assert_eq!(e("1/0"), vec![2, 0]);
        assert_eq!(e("1%0"), vec![2, 0]);
        assert_eq!(e("1/0 +"), vec![1, 0]);
        assert_eq!(e("1/0a"), vec![1, 0]);
        assert_eq!(e("--2"), vec![0, 2]);
        assert_eq!(e("- - 2"), vec![0, 2]);
        assert_eq!(e("-9223372036854775808"), vec![3, 0]);
        assert_eq!(e("-9223372036854775807-1"), vec![0, i64::MIN]);
        assert_eq!(e("9223372036854775807"), vec![0, i64::MAX]);
        assert_eq!(e("0009223372036854775807"), vec![0, i64::MAX]);
        assert_eq!(e("9223372036854775807+1"), vec![3, 0]);
        assert_eq!(e("(-9223372036854775807-1)/-1"), vec![3, 0]);
        assert_eq!(e("-(-9223372036854775807-1)"), vec![3, 0]);
        assert_eq!(e("(-9223372036854775807-1)%-1"), vec![0, 0]);
        assert_eq!(e("1/0+99999999999999999999"), vec![2, 0]);
        assert_eq!(e("99999999999999999999+1/0"), vec![3, 0]);
        assert_eq!(e("99999999999999999999*0"), vec![3, 0]);
        assert_eq!(e("(1/0)*(9223372036854775807+1)"), vec![2, 0]);
        assert_eq!(e("((((2))))*(3+4)%5"), vec![0, 4]);
        assert_eq!(e("5--3"), vec![0, 8]);
        assert_eq!(e("2*-3"), vec![0, -6]);
        assert_eq!(e("-(2+3)*4"), vec![0, -20]);
        assert_eq!(e("1\t+2"), vec![1, 0]);
        assert_eq!(e("10 % 3 * 2"), vec![0, 2]);
        assert_eq!(e("0/5"), vec![0, 0]);
        assert_eq!(e("3000000000*3000000000*3000000000"), vec![3, 0]);
    }
}
