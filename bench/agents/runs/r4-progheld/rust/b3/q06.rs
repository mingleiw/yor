// Task q06: json_query

enum Val {
    Num(i64),
    Str(i64),
    Bool(bool),
    Null,
    Arr(Vec<Val>),
    Obj(Vec<(Vec<i64>, Val)>),
}

const LIMIT: i64 = 1_000_000_000_000_000;

struct Parser<'a> {
    d: &'a [i64],
    i: usize,
}

impl<'a> Parser<'a> {
    fn peek(&self) -> Option<i64> {
        self.d.get(self.i).copied()
    }
    fn here(&self) -> i64 {
        self.i as i64
    }
    fn ws(&mut self) {
        while let Some(c) = self.peek() {
            if c == 32 || c == 10 {
                self.i += 1;
            } else {
                break;
            }
        }
    }
    fn value(&mut self) -> Result<Val, i64> {
        match self.peek() {
            None => Err(self.here()),
            Some(c) => {
                if c == b'{' as i64 {
                    self.object()
                } else if c == b'[' as i64 {
                    self.array()
                } else if c == b'"' as i64 {
                    let (_, n) = self.string()?;
                    Ok(Val::Str(n))
                } else if c == b'-' as i64 || (c >= b'0' as i64 && c <= b'9' as i64) {
                    self.number()
                } else if c == b't' as i64 {
                    self.lit(b"true")?;
                    Ok(Val::Bool(true))
                } else if c == b'f' as i64 {
                    self.lit(b"false")?;
                    Ok(Val::Bool(false))
                } else if c == b'n' as i64 {
                    self.lit(b"null")?;
                    Ok(Val::Null)
                } else {
                    Err(self.here())
                }
            }
        }
    }
    fn lit(&mut self, w: &[u8]) -> Result<(), i64> {
        for &ch in w {
            if self.peek() != Some(ch as i64) {
                return Err(self.here());
            }
            self.i += 1;
        }
        Ok(())
    }
    // Assumes current char is '"'. Returns (unescaped chars, count).
    fn string(&mut self) -> Result<(Vec<i64>, i64), i64> {
        self.i += 1;
        let mut out = Vec::new();
        loop {
            match self.peek() {
                None => return Err(self.here()),
                Some(c) => {
                    if c == b'"' as i64 {
                        self.i += 1;
                        let n = out.len() as i64;
                        return Ok((out, n));
                    } else if c == b'\\' as i64 {
                        self.i += 1;
                        match self.peek() {
                            None => return Err(self.here()),
                            Some(e) => {
                                if e == b'"' as i64 || e == b'\\' as i64 {
                                    out.push(e);
                                } else if e == b'n' as i64 {
                                    out.push(10);
                                } else {
                                    return Err(self.here());
                                }
                                self.i += 1;
                            }
                        }
                    } else if (32..=126).contains(&c) {
                        out.push(c);
                        self.i += 1;
                    } else {
                        return Err(self.here());
                    }
                }
            }
        }
    }
    fn number(&mut self) -> Result<Val, i64> {
        let p0 = self.here();
        let mut neg = false;
        if self.peek() == Some(b'-' as i64) {
            neg = true;
            self.i += 1;
        }
        let is_digit = |c: i64| c >= b'0' as i64 && c <= b'9' as i64;
        let mut val: i64 = 0;
        match self.peek() {
            None => return Err(self.here()),
            Some(c) if c == b'0' as i64 => {
                self.i += 1;
            }
            Some(c) if is_digit(c) => {
                while let Some(c) = self.peek() {
                    if !is_digit(c) {
                        break;
                    }
                    let dg = c - b'0' as i64;
                    if val <= LIMIT {
                        val = val * 10 + dg;
                    }
                    self.i += 1;
                }
            }
            Some(_) => return Err(self.here()),
        }
        if val > LIMIT {
            return Err(p0);
        }
        Ok(Val::Num(if neg { -val } else { val }))
    }
    fn object(&mut self) -> Result<Val, i64> {
        self.i += 1;
        self.ws();
        let mut members: Vec<(Vec<i64>, Val)> = Vec::new();
        if self.peek() == Some(b'}' as i64) {
            self.i += 1;
            return Ok(Val::Obj(members));
        }
        loop {
            if self.peek() != Some(b'"' as i64) {
                return Err(self.here());
            }
            let kpos = self.here();
            let (key, _) = self.string()?;
            if members.iter().any(|(k, _)| *k == key) {
                return Err(kpos);
            }
            self.ws();
            if self.peek() != Some(b':' as i64) {
                return Err(self.here());
            }
            self.i += 1;
            self.ws();
            let v = self.value()?;
            members.push((key, v));
            self.ws();
            match self.peek() {
                Some(c) if c == b',' as i64 => {
                    self.i += 1;
                    self.ws();
                }
                Some(c) if c == b'}' as i64 => {
                    self.i += 1;
                    return Ok(Val::Obj(members));
                }
                _ => return Err(self.here()),
            }
        }
    }
    fn array(&mut self) -> Result<Val, i64> {
        self.i += 1;
        self.ws();
        let mut elems = Vec::new();
        if self.peek() == Some(b']' as i64) {
            self.i += 1;
            return Ok(Val::Arr(elems));
        }
        loop {
            let v = self.value()?;
            elems.push(v);
            self.ws();
            match self.peek() {
                Some(c) if c == b',' as i64 => {
                    self.i += 1;
                    self.ws();
                }
                Some(c) if c == b']' as i64 => {
                    self.i += 1;
                    return Ok(Val::Arr(elems));
                }
                _ => return Err(self.here()),
            }
        }
    }
}

fn parse_doc(d: &[i64]) -> Result<Val, i64> {
    let mut p = Parser { d, i: 0 };
    p.ws();
    let v = p.value()?;
    p.ws();
    if p.i < d.len() {
        return Err(p.here());
    }
    Ok(v)
}

enum Step {
    Name(Vec<i64>),
    Wild,
    Desc(Vec<i64>),
    Index(i64),
}

fn is_name_char(c: i64) -> bool {
    (c >= b'A' as i64 && c <= b'Z' as i64)
        || (c >= b'a' as i64 && c <= b'z' as i64)
        || (c >= b'0' as i64 && c <= b'9' as i64)
        || c == b'_' as i64
}

fn parse_path(p: &[i64]) -> Result<Vec<Step>, i64> {
    let len = p.len();
    if len == 0 || p[0] != b'$' as i64 {
        return Err(0);
    }
    let mut steps = Vec::new();
    let mut i = 1usize;
    let read_name = |i: &mut usize| -> Result<Vec<i64>, i64> {
        if *i >= len {
            return Err(len as i64);
        }
        if !is_name_char(p[*i]) {
            return Err(*i as i64);
        }
        let mut name = Vec::new();
        while *i < len && is_name_char(p[*i]) {
            name.push(p[*i]);
            *i += 1;
        }
        Ok(name)
    };
    while i < len {
        let c = p[i];
        if c == b'.' as i64 {
            i += 1;
            if i >= len {
                return Err(len as i64);
            }
            let c2 = p[i];
            if c2 == b'.' as i64 {
                i += 1;
                let name = read_name(&mut i)?;
                steps.push(Step::Desc(name));
            } else if c2 == b'*' as i64 {
                i += 1;
                steps.push(Step::Wild);
            } else {
                let name = read_name(&mut i)?;
                steps.push(Step::Name(name));
            }
        } else if c == b'[' as i64 {
            i += 1;
            if i >= len {
                return Err(len as i64);
            }
            if p[i] == b'*' as i64 {
                i += 1;
                if i >= len {
                    return Err(len as i64);
                }
                if p[i] != b']' as i64 {
                    return Err(i as i64);
                }
                i += 1;
                steps.push(Step::Wild);
            } else {
                let mut neg = false;
                if p[i] == b'-' as i64 {
                    neg = true;
                    i += 1;
                }
                let mut count = 0;
                let mut val: i64 = 0;
                loop {
                    if i >= len {
                        return Err(len as i64);
                    }
                    let d = p[i];
                    if d >= b'0' as i64 && d <= b'9' as i64 {
                        if count == 9 {
                            return Err(i as i64);
                        }
                        count += 1;
                        val = val * 10 + (d - b'0' as i64);
                        i += 1;
                    } else if d == b']' as i64 {
                        if count == 0 {
                            return Err(i as i64);
                        }
                        i += 1;
                        break;
                    } else {
                        return Err(i as i64);
                    }
                }
                steps.push(Step::Index(if neg { -val } else { val }));
            }
        } else {
            return Err(i as i64);
        }
    }
    Ok(steps)
}

fn collect_desc<'v>(v: &'v Val, key: &[i64], out: &mut Vec<&'v Val>) {
    match v {
        Val::Obj(ms) => {
            for (k, mv) in ms {
                if k.as_slice() == key {
                    out.push(mv);
                }
                collect_desc(mv, key, out);
            }
        }
        Val::Arr(es) => {
            for e in es {
                collect_desc(e, key, out);
            }
        }
        _ => {}
    }
}

pub fn json_query(doc: &[i64], path: &[i64]) -> Vec<i64> {
    let root = match parse_doc(doc) {
        Ok(v) => v,
        Err(p) => return vec![-1, p],
    };
    let steps = match parse_path(path) {
        Ok(s) => s,
        Err(p) => return vec![-2, p],
    };
    let mut cur: Vec<&Val> = vec![&root];
    for st in &steps {
        let mut next: Vec<&Val> = Vec::new();
        for &v in &cur {
            match st {
                Step::Name(name) => {
                    if let Val::Obj(ms) = v {
                        if let Some((_, mv)) = ms.iter().find(|(k, _)| k == name) {
                            next.push(mv);
                        }
                    }
                }
                Step::Wild => match v {
                    Val::Obj(ms) => next.extend(ms.iter().map(|(_, mv)| mv)),
                    Val::Arr(es) => next.extend(es.iter()),
                    _ => {}
                },
                Step::Desc(name) => collect_desc(v, name, &mut next),
                Step::Index(i) => {
                    if let Val::Arr(es) = v {
                        let n = es.len() as i64;
                        let idx = if *i < 0 { n + *i } else { *i };
                        if idx >= 0 && idx < n {
                            next.push(&es[idx as usize]);
                        }
                    }
                }
            }
        }
        cur = next;
    }
    let mut res = vec![cur.len() as i64];
    for v in cur {
        let (k, x) = match v {
            Val::Num(n) => (0, *n),
            Val::Str(n) => (1, *n),
            Val::Bool(b) => (2, if *b { 1 } else { 0 }),
            Val::Null => (3, 0),
            Val::Arr(es) => (4, es.len() as i64),
            Val::Obj(ms) => (5, ms.len() as i64),
        };
        res.push(k);
        res.push(x);
    }
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    fn s(x: &str) -> Vec<i64> {
        x.bytes().map(|b| b as i64).collect()
    }
    fn q(d: &str, p: &str) -> Vec<i64> {
        json_query(&s(d), &s(p))
    }
    #[test]
    fn docs() {
        assert_eq!(q(r#"{"a":[1,2,{"b":3}],"b":true}"#, "$..b"), vec![2, 0, 3, 2, 1]);
        assert_eq!(q("[1,2,3]", "$[-1]"), vec![1, 0, 3]);
        assert_eq!(q("[1,2,3]", "$[*]"), vec![3, 0, 1, 0, 2, 0, 3]);
        assert_eq!(q("[1,2,3]", "$[-4]"), vec![0]);
        assert_eq!(q("[1,2,3]", "$[0002]"), vec![1, 0, 3]);
        assert_eq!(q("", "$"), vec![-1, 0]);
        assert_eq!(q("  ", "$"), vec![-1, 2]);
        assert_eq!(q("01", "$"), vec![-1, 1]);
        assert_eq!(q(r#"{"a":1,"a":2}"#, "$"), vec![-1, 7]);
        assert_eq!(q(r#"{"a":1,"a""#, "$"), vec![-1, 7]);
        assert_eq!(q(r#"{"a\"":1,"a\"":2}"#, "$"), vec![-1, 9]);
        assert_eq!(q("[1,]", "$"), vec![-1, 3]);
        assert_eq!(q("tru", "$"), vec![-1, 3]);
        assert_eq!(q("trux", "$"), vec![-1, 3]);
        assert_eq!(q("truex", "$"), vec![-1, 4]);
        assert_eq!(q("[10000000000000000]", "$"), vec![-1, 1]);
        assert_eq!(q("[99999999999999999999999999x", "$"), vec![-1, 1]);
        assert_eq!(q("99999999999999999999999999", "$"), vec![-1, 0]);
        assert_eq!(q("[1000000000000000]", "$[0]"), vec![1, 0, 1000000000000000]);
        assert_eq!(q("-1000000000000000", "$"), vec![1, 0, -1000000000000000]);
        assert_eq!(q("-1000000000000001", "$"), vec![-1, 0]);
        assert_eq!(q("-", "$"), vec![-1, 1]);
        assert_eq!(q("-a", "$"), vec![-1, 1]);
        assert_eq!(q("-0", "$"), vec![1, 0, 0]);
        assert_eq!(q(r#""a\nb""#, "$"), vec![1, 1, 3]);
        assert_eq!(q(r#""a\x""#, "$"), vec![-1, 3]);
        assert_eq!(q("\"a\nb\"", "$"), vec![-1, 2]);
        assert_eq!(q("\"ab", "$"), vec![-1, 3]);
        assert_eq!(q("\n[ ]\n", "$"), vec![1, 4, 0]);
        assert_eq!(q("{ }", "$"), vec![1, 5, 0]);
        assert_eq!(q("{,}", "$"), vec![-1, 1]);
        assert_eq!(q(r#"{"a":1,}"#, "$"), vec![-1, 7]);
        assert_eq!(q(r#"{"a" 1}"#, "$"), vec![-1, 5]);
        assert_eq!(q("[1 2]", "$"), vec![-1, 3]);
        assert_eq!(q("[1] [", "$"), vec![-1, 4]);
        assert_eq!(q("[", "$"), vec![-1, 1]);
        assert_eq!(q("[null,false]", "$.*"), vec![2, 3, 0, 2, 0]);
        let d = r#"{"x":{"y":1},"z":[{"y":2}]}"#;
        assert_eq!(q(d, "$.*"), vec![2, 5, 1, 4, 1]);
        assert_eq!(q(d, "$..y"), vec![2, 0, 1, 0, 2]);
        assert_eq!(q(d, "$.x.y"), vec![1, 0, 1]);
        assert_eq!(q(d, "$.q"), vec![0]);
        assert_eq!(q(d, "$[0]"), vec![0]);
        assert_eq!(q(d, "$.z[0].y"), vec![1, 0, 2]);
        assert_eq!(q(r#"{"a":{"a":{"a":1}}}"#, "$..a"), vec![3, 5, 1, 5, 1, 0, 1]);
        assert_eq!(q(r#"{"a":{"a":{"a":1}}}"#, "$..a..a"), vec![3, 5, 1, 0, 1, 0, 1]);
    }
    #[test]
    fn paths() {
        assert_eq!(q("1", ""), vec![-2, 0]);
        assert_eq!(q("1", "x"), vec![-2, 0]);
        assert_eq!(q("1", "$"), vec![1, 0, 1]);
        assert_eq!(q("1", "$."), vec![-2, 2]);
        assert_eq!(q("1", "$.."), vec![-2, 3]);
        assert_eq!(q("1", "$..*"), vec![-2, 3]);
        assert_eq!(q("1", "$[1234567890]"), vec![-2, 11]);
        assert_eq!(q("[1]", "$[123456789]"), vec![0]);
        assert_eq!(q("1", "$[-]"), vec![-2, 3]);
        assert_eq!(q("1", "$[]"), vec![-2, 2]);
        assert_eq!(q("1", "$["), vec![-2, 2]);
        assert_eq!(q("1", "$[*"), vec![-2, 3]);
        assert_eq!(q("1", "$[1"), vec![-2, 3]);
        assert_eq!(q("1", "$x"), vec![-2, 1]);
        assert_eq!(q("1", "$.a b"), vec![-2, 3]);
        assert_eq!(q("1", "$ "), vec![-2, 1]);
        assert_eq!(q("1", "$.a.b[*].*..c[-3]"), vec![0]);
        assert_eq!(q("[1", "$.."), vec![-1, 2]);
    }
}
