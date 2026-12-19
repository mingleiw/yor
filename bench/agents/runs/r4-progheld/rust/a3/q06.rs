// Task q06: json_query

enum JVal {
    Num(i64),
    Str(i64),
    Bool(bool),
    Null,
    Arr(Vec<JVal>),
    Obj(Vec<(Vec<i64>, JVal)>),
}

const LIMIT: i64 = 1_000_000_000_000_000;

struct DocParser<'a> {
    s: &'a [i64],
    pos: usize,
}

impl<'a> DocParser<'a> {
    fn peek(&self) -> Option<i64> {
        self.s.get(self.pos).copied()
    }
    fn len_err(&self) -> i64 {
        self.s.len() as i64
    }
    fn skip_ws(&mut self) {
        while let Some(c) = self.peek() {
            if c == 32 || c == 10 {
                self.pos += 1;
            } else {
                break;
            }
        }
    }
    fn parse_value(&mut self) -> Result<JVal, i64> {
        let c = match self.peek() {
            None => return Err(self.len_err()),
            Some(c) => c,
        };
        match c {
            123 => self.parse_object(),
            91 => self.parse_array(),
            34 => {
                let (_, cnt) = self.parse_string()?;
                Ok(JVal::Str(cnt))
            }
            45 | 48..=57 => self.parse_number(),
            116 => {
                self.literal(b"true")?;
                Ok(JVal::Bool(true))
            }
            102 => {
                self.literal(b"false")?;
                Ok(JVal::Bool(false))
            }
            110 => {
                self.literal(b"null")?;
                Ok(JVal::Null)
            }
            _ => Err(self.pos as i64),
        }
    }
    fn literal(&mut self, w: &[u8]) -> Result<(), i64> {
        for &b in w {
            match self.peek() {
                None => return Err(self.len_err()),
                Some(c) if c == b as i64 => self.pos += 1,
                Some(_) => return Err(self.pos as i64),
            }
        }
        Ok(())
    }
    fn parse_number(&mut self) -> Result<JVal, i64> {
        let start = self.pos;
        let mut neg = false;
        if self.peek() == Some(45) {
            neg = true;
            self.pos += 1;
        }
        let mut val: i64 = 0;
        match self.peek() {
            None => return Err(self.len_err()),
            Some(48) => {
                self.pos += 1;
            }
            Some(c) if (49..=57).contains(&c) => {
                while let Some(d) = self.peek() {
                    if (48..=57).contains(&d) {
                        val = val * 10 + (d - 48);
                        if val > LIMIT {
                            val = LIMIT + 1;
                        }
                        self.pos += 1;
                    } else {
                        break;
                    }
                }
            }
            Some(_) => return Err(self.pos as i64),
        }
        if val > LIMIT {
            return Err(start as i64);
        }
        Ok(JVal::Num(if neg { -val } else { val }))
    }
    /// At an opening quote. Returns (unescaped chars, count).
    fn parse_string(&mut self) -> Result<(Vec<i64>, i64), i64> {
        self.pos += 1; // opening quote
        let mut out: Vec<i64> = Vec::new();
        loop {
            match self.peek() {
                None => return Err(self.len_err()),
                Some(34) => {
                    self.pos += 1;
                    let n = out.len() as i64;
                    return Ok((out, n));
                }
                Some(92) => {
                    self.pos += 1;
                    match self.peek() {
                        None => return Err(self.len_err()),
                        Some(34) => out.push(34),
                        Some(92) => out.push(92),
                        Some(110) => out.push(10),
                        Some(_) => return Err(self.pos as i64),
                    }
                    self.pos += 1;
                }
                Some(c) if (32..=126).contains(&c) => {
                    out.push(c);
                    self.pos += 1;
                }
                Some(_) => return Err(self.pos as i64),
            }
        }
    }
    fn parse_object(&mut self) -> Result<JVal, i64> {
        self.pos += 1; // '{'
        let mut members: Vec<(Vec<i64>, JVal)> = Vec::new();
        self.skip_ws();
        match self.peek() {
            None => return Err(self.len_err()),
            Some(125) => {
                self.pos += 1;
                return Ok(JVal::Obj(members));
            }
            _ => {}
        }
        loop {
            // expect key string
            match self.peek() {
                None => return Err(self.len_err()),
                Some(34) => {}
                Some(_) => return Err(self.pos as i64),
            }
            let kstart = self.pos;
            let (key, _) = self.parse_string()?;
            if members.iter().any(|(k, _)| *k == key) {
                return Err(kstart as i64);
            }
            self.skip_ws();
            match self.peek() {
                None => return Err(self.len_err()),
                Some(58) => self.pos += 1,
                Some(_) => return Err(self.pos as i64),
            }
            self.skip_ws();
            let v = self.parse_value()?;
            members.push((key, v));
            self.skip_ws();
            match self.peek() {
                None => return Err(self.len_err()),
                Some(44) => {
                    self.pos += 1;
                    self.skip_ws();
                }
                Some(125) => {
                    self.pos += 1;
                    return Ok(JVal::Obj(members));
                }
                Some(_) => return Err(self.pos as i64),
            }
        }
    }
    fn parse_array(&mut self) -> Result<JVal, i64> {
        self.pos += 1; // '['
        let mut elems: Vec<JVal> = Vec::new();
        self.skip_ws();
        match self.peek() {
            None => return Err(self.len_err()),
            Some(93) => {
                self.pos += 1;
                return Ok(JVal::Arr(elems));
            }
            _ => {}
        }
        loop {
            let v = self.parse_value()?;
            elems.push(v);
            self.skip_ws();
            match self.peek() {
                None => return Err(self.len_err()),
                Some(44) => {
                    self.pos += 1;
                    self.skip_ws();
                }
                Some(93) => {
                    self.pos += 1;
                    return Ok(JVal::Arr(elems));
                }
                Some(_) => return Err(self.pos as i64),
            }
        }
    }
}

fn parse_doc(doc: &[i64]) -> Result<JVal, i64> {
    let mut p = DocParser { s: doc, pos: 0 };
    p.skip_ws();
    let v = p.parse_value()?;
    p.skip_ws();
    if p.pos < doc.len() {
        return Err(p.pos as i64);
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
    (65..=90).contains(&c) || (97..=122).contains(&c) || (48..=57).contains(&c) || c == 95
}

fn is_digit(c: i64) -> bool {
    (48..=57).contains(&c)
}

fn parse_path(path: &[i64]) -> Result<Vec<Step>, i64> {
    let n = path.len();
    let at = |i: usize| -> Option<i64> { path.get(i).copied() };
    let mut steps = Vec::new();
    match at(0) {
        None => return Err(0),
        Some(36) => {}
        Some(_) => return Err(0),
    }
    let mut i = 1usize;
    let read_name = |mut i: usize| -> Result<(Vec<i64>, usize), i64> {
        match at(i) {
            None => return Err(n as i64),
            Some(c) if is_name_char(c) => {}
            Some(_) => return Err(i as i64),
        }
        let mut name = Vec::new();
        while let Some(c) = at(i) {
            if is_name_char(c) {
                name.push(c);
                i += 1;
            } else {
                break;
            }
        }
        Ok((name, i))
    };
    while i < n {
        match path[i] {
            46 => {
                // '.'
                i += 1;
                match at(i) {
                    None => return Err(n as i64),
                    Some(42) => {
                        steps.push(Step::Wild);
                        i += 1;
                    }
                    Some(46) => {
                        i += 1;
                        let (name, ni) = read_name(i)?;
                        steps.push(Step::Desc(name));
                        i = ni;
                    }
                    Some(_) => {
                        let (name, ni) = read_name(i)?;
                        steps.push(Step::Name(name));
                        i = ni;
                    }
                }
            }
            91 => {
                // '['
                i += 1;
                match at(i) {
                    None => return Err(n as i64),
                    Some(42) => {
                        i += 1;
                        match at(i) {
                            None => return Err(n as i64),
                            Some(93) => {
                                i += 1;
                                steps.push(Step::Wild);
                            }
                            Some(_) => return Err(i as i64),
                        }
                    }
                    Some(c) if c == 45 || is_digit(c) => {
                        let mut neg = false;
                        if c == 45 {
                            neg = true;
                            i += 1;
                        }
                        let mut val: i64 = 0;
                        let mut cnt = 0;
                        loop {
                            match at(i) {
                                None => return Err(n as i64),
                                Some(d) if is_digit(d) => {
                                    if cnt == 9 {
                                        return Err(i as i64);
                                    }
                                    val = val * 10 + (d - 48);
                                    cnt += 1;
                                    i += 1;
                                }
                                Some(93) if cnt >= 1 => {
                                    i += 1;
                                    break;
                                }
                                Some(_) => return Err(i as i64),
                            }
                        }
                        steps.push(Step::Index(if neg { -val } else { val }));
                    }
                    Some(_) => return Err(i as i64),
                }
            }
            _ => return Err(i as i64),
        }
    }
    Ok(steps)
}

fn collect_desc<'a>(v: &'a JVal, name: &[i64], out: &mut Vec<&'a JVal>) {
    match v {
        JVal::Obj(ms) => {
            for (k, val) in ms {
                if k.as_slice() == name {
                    out.push(val);
                }
                collect_desc(val, name, out);
            }
        }
        JVal::Arr(es) => {
            for e in es {
                collect_desc(e, name, out);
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
    let mut cur: Vec<&JVal> = vec![&root];
    for st in &steps {
        let mut next: Vec<&JVal> = Vec::new();
        for &v in &cur {
            match st {
                Step::Name(name) => {
                    if let JVal::Obj(ms) = v {
                        if let Some((_, val)) = ms.iter().find(|(k, _)| k == name) {
                            next.push(val);
                        }
                    }
                }
                Step::Wild => match v {
                    JVal::Obj(ms) => next.extend(ms.iter().map(|(_, val)| val)),
                    JVal::Arr(es) => next.extend(es.iter()),
                    _ => {}
                },
                Step::Desc(name) => collect_desc(v, name, &mut next),
                Step::Index(i) => {
                    if let JVal::Arr(es) = v {
                        let len = es.len() as i64;
                        let idx = if *i < 0 { len + *i } else { *i };
                        if idx >= 0 && idx < len {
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
            JVal::Num(n) => (0, *n),
            JVal::Str(c) => (1, *c),
            JVal::Bool(b) => (2, if *b { 1 } else { 0 }),
            JVal::Null => (3, 0),
            JVal::Arr(es) => (4, es.len() as i64),
            JVal::Obj(ms) => (5, ms.len() as i64),
        };
        res.push(k);
        res.push(x);
    }
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    fn c(s: &str) -> Vec<i64> {
        s.bytes().map(|b| b as i64).collect()
    }
    fn q(d: &str, p: &str) -> Vec<i64> {
        json_query(&c(d), &c(p))
    }
    #[test]
    fn basic() {
        let d = "{\"a\":[1,2,{\"b\":3}],\"b\":\"x\\ny\"}";
        assert_eq!(q(d, "$..b"), vec![2, 0, 3, 1, 3]);
        assert_eq!(q(d, "$.a[-1].b"), vec![1, 0, 3]);
        assert_eq!(q(d, "$.a[*]"), vec![3, 0, 1, 0, 2, 5, 1]);
        assert_eq!(q(d, "$.*"), vec![2, 4, 3, 1, 3]);
        assert_eq!(q(d, "$[*]"), vec![2, 4, 3, 1, 3]);
        assert_eq!(q(d, "$"), vec![1, 5, 2]);
        assert_eq!(q(d, "$.a[3]"), vec![0]);
        assert_eq!(q(d, "$.a[-4]"), vec![0]);
        assert_eq!(q(d, "$.a[-3]"), vec![1, 0, 1]);
        assert_eq!(q(d, "$.a[000000002].b"), vec![1, 0, 3]);
        assert_eq!(q(d, "$.a.b"), vec![0]);
        assert_eq!(q(" [true,false,null,-0, -1000000000000000] ", "$[*]"),
            vec![5, 2, 1, 2, 0, 3, 0, 0, 0, 0, -1000000000000000]);
        // doc errors
        assert_eq!(q("", "$"), vec![-1, 0]);
        assert_eq!(q("  ", "$"), vec![-1, 2]);
        assert_eq!(q("[1,]", "$"), vec![-1, 3]);
        assert_eq!(q("{\"a\":1,\"a\":2}", "$"), vec![-1, 7]);
        assert_eq!(q("{\"a\":1,\"\\n\":2,\"\\n\"", "$"), vec![-1, 14]);
        assert_eq!(q("[1000000000000001", "$"), vec![-1, 1]);
        assert_eq!(q("[-1000000000000001]", "$"), vec![-1, 1]);
        assert_eq!(q("[1000000000000000]", "$"), vec![1, 4, 1]);
        assert_eq!(q("01", "$"), vec![-1, 1]);
        assert_eq!(q("[tru", "$"), vec![-1, 4]);
        assert_eq!(q("[trux]", "$"), vec![-1, 4]);
        assert_eq!(q("\"a\nb\"", "$"), vec![-1, 2]);
        assert_eq!(q("\"\\x\"", "$"), vec![-1, 2]);
        assert_eq!(q("[1 2]", "$"), vec![-1, 3]);
        assert_eq!(q("-", "$"), vec![-1, 1]);
        assert_eq!(q("-a", "$"), vec![-1, 1]);
        assert_eq!(q("{,}", "$"), vec![-1, 1]);
        assert_eq!(q("{\"a\" : 1 , }", "$"), vec![-1, 11]);
        assert_eq!(q("[]x", "x"), vec![-1, 2]);
        // path errors
        assert_eq!(q("1", ""), vec![-2, 0]);
        assert_eq!(q("1", "a"), vec![-2, 0]);
        assert_eq!(q("1", "$."), vec![-2, 2]);
        assert_eq!(q("1", "$..*"), vec![-2, 3]);
        assert_eq!(q("1", "$.."), vec![-2, 3]);
        assert_eq!(q("1", "$[1234567890]"), vec![-2, 11]);
        assert_eq!(q("1", "$[123456789]"), vec![0]);
        assert_eq!(q("1", "$["), vec![-2, 2]);
        assert_eq!(q("1", "$[-]"), vec![-2, 3]);
        assert_eq!(q("1", "$[]"), vec![-2, 2]);
        assert_eq!(q("1", "$.a b"), vec![-2, 3]);
        assert_eq!(q("1", "$[*"), vec![-2, 3]);
        assert_eq!(q("1", "$[1"), vec![-2, 3]);
        assert_eq!(q("1", "$.-"), vec![-2, 2]);
        assert_eq!(q("1", "$$"), vec![-2, 1]);
        assert_eq!(q("{\"a\":{\"a\":1}}", "$..a"), vec![2, 5, 1, 0, 1]);
        assert_eq!(q("{\"a\":{\"a\":1}}", "$..a..a"), vec![1, 0, 1]);
        assert_eq!(q("[[1,2],[3]]", "$[*][*]"), vec![3, 0, 1, 0, 2, 0, 3]);
        assert_eq!(q("{\"\":1}", "$.*"), vec![1, 0, 1]);
    }
}
