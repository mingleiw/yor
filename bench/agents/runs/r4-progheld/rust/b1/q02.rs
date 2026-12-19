fn trim_sp(s: &[u8]) -> &[u8] {
    let mut a = 0;
    let mut b = s.len();
    while a < b && s[a] == b' ' {
        a += 1;
    }
    while b > a && s[b - 1] == b' ' {
        b -= 1;
    }
    &s[a..b]
}

// Returns list of items: Some(letter) or None for '|'. None on invalid.
fn parse_words(s: &[u8], vars: &[Option<Vec<usize>>], allow_bar: bool) -> Option<Vec<Option<usize>>> {
    let mut out = Vec::new();
    for w in s.split(|&c| c == b' ') {
        if w.is_empty() {
            continue;
        }
        if w.len() == 1 && w[0].is_ascii_lowercase() {
            out.push(Some((w[0] - b'a') as usize));
        } else if w == b"|" && allow_bar {
            out.push(None);
        } else if w.len() == 2 && w[0] == b'$' && w[1].is_ascii_uppercase() {
            match &vars[(w[1] - b'A') as usize] {
                Some(v) => out.extend(v.iter().map(|&x| Some(x))),
                None => return None,
            }
        } else {
            return None;
        }
    }
    Some(out)
}

struct B {
    has_rule: [bool; 26],
    phony: [bool; 26],
    normal: Vec<Vec<usize>>,
    order: Vec<Vec<usize>>,
    times: Vec<i64>,
    state: [u8; 26],
    clock: i64,
    rebuilt: Vec<i64>,
}

impl B {
    fn make(&mut self, x: usize, y: i64) -> Result<(), Vec<i64>> {
        if self.state[x] == 2 {
            return Ok(());
        }
        if self.state[x] == 1 {
            return Err(vec![-3, x as i64]);
        }
        if !self.has_rule[x] && !self.phony[x] {
            if self.times[x] >= 0 {
                self.state[x] = 2;
                return Ok(());
            }
            return Err(vec![-2, x as i64, y]);
        }
        self.state[x] = 1;
        let normal = self.normal[x].clone();
        let order = self.order[x].clone();
        for &d in normal.iter().chain(order.iter()) {
            self.make(d, x as i64)?;
        }
        let rebuild = self.phony[x]
            || self.times[x] == -1
            || normal.iter().any(|&d| self.times[d] > self.times[x]);
        if rebuild {
            self.rebuilt.push(x as i64);
            self.times[x] = self.clock;
            self.clock += 1;
        }
        self.state[x] = 2;
        Ok(())
    }
}

pub fn make_build(src: &[i64], times: &[i64], goals: &[i64]) -> Vec<i64> {
    let text: Vec<u8> = src
        .iter()
        .map(|&c| if (0..=127).contains(&c) { c as u8 } else { 0 })
        .collect();
    let mut vars: Vec<Option<Vec<usize>>> = vec![None; 26];
    let mut has_rule = [false; 26];
    let mut phony = [false; 26];
    let mut normal: Vec<Vec<usize>> = vec![Vec::new(); 26];
    let mut order: Vec<Vec<usize>> = vec![Vec::new(); 26];
    for (li, line) in text.split(|&c| c == b'\n').enumerate() {
        let lno = li as i64 + 1;
        let line = match line.iter().position(|&c| c == b'#') {
            Some(p) => &line[..p],
            None => line,
        };
        if line.iter().all(|&c| c == b' ') {
            continue;
        }
        let eq = line.iter().position(|&c| c == b'=');
        let colon = line.iter().position(|&c| c == b':');
        let is_var = match (eq, colon) {
            (Some(e), Some(c)) => c > e,
            (Some(_), None) => true,
            _ => false,
        };
        if is_var {
            let e = eq.unwrap();
            let name = trim_sp(&line[..e]);
            if name.len() != 1 || !name[0].is_ascii_uppercase() {
                return vec![-1, lno];
            }
            let words = match parse_words(&line[e + 1..], &vars, false) {
                Some(w) => w,
                None => return vec![-1, lno],
            };
            vars[(name[0] - b'A') as usize] = Some(words.into_iter().map(|w| w.unwrap()).collect());
        } else if let Some(c) = colon {
            let target = trim_sp(&line[..c]);
            let words = match parse_words(&line[c + 1..], &vars, true) {
                Some(w) => w,
                None => return vec![-1, lno],
            };
            if target == b".PHONY" {
                if words.iter().any(|w| w.is_none()) {
                    return vec![-1, lno];
                }
                for w in words {
                    phony[w.unwrap()] = true;
                }
            } else if target.len() == 1 && target[0].is_ascii_lowercase() {
                if words.iter().filter(|w| w.is_none()).count() > 1 {
                    return vec![-1, lno];
                }
                let t = (target[0] - b'a') as usize;
                has_rule[t] = true;
                let mut after = false;
                for w in words {
                    match w {
                        None => after = true,
                        Some(l) => {
                            if after {
                                order[t].push(l)
                            } else {
                                normal[t].push(l)
                            }
                        }
                    }
                }
            } else {
                return vec![-1, lno];
            }
        } else {
            return vec![-1, lno];
        }
    }
    let tv: Vec<i64> = times.to_vec();
    let clock = 1 + tv.iter().copied().max().unwrap_or(-1);
    let mut b = B {
        has_rule,
        phony,
        normal,
        order,
        times: tv,
        state: [0; 26],
        clock,
        rebuilt: Vec::new(),
    };
    for &g in goals {
        if let Err(e) = b.make(g as usize, -1) {
            return e;
        }
    }
    let mut r = vec![b.rebuilt.len() as i64];
    r.extend(b.rebuilt.iter().copied());
    for &g in goals {
        r.push(b.times[g as usize]);
    }
    r
}

#[cfg(test)]
mod tests {
    use super::*;
    fn r(s: &str, t: &[(char, i64)], g: &str) -> Vec<i64> {
        let v: Vec<i64> = s.bytes().map(|b| b as i64).collect();
        let mut times = vec![-1i64; 26];
        for &(c, x) in t {
            times[(c as u8 - b'a') as usize] = x;
        }
        let goals: Vec<i64> = g.bytes().map(|b| (b - b'a') as i64).collect();
        make_build(&v, &times, &goals)
    }
    #[test]
    fn t() {
        assert_eq!(r("a: b c\n", &[('b', 5), ('c', 3), ('a', 4)], "a"), vec![1, 0, 6]);
        assert_eq!(r("a: b c\n", &[('b', 2), ('c', 3), ('a', 4)], "a"), vec![0, 4]);
        assert_eq!(r("a: b", &[], "a"), vec![-2, 1, 0]);
        assert_eq!(r("", &[], "d"), vec![-2, 3, -1]);
        assert_eq!(r("", &[('d', 3)], "dd"), vec![0, 3, 3]);
        assert_eq!(r("a: b\nb: a", &[], "a"), vec![-3, 0]);
        assert_eq!(r("A = x\nB = $C\n", &[], "a"), vec![-1, 2]);
        assert_eq!(r("a: b\n.PHONY: a\n", &[('b', 1), ('a', 5)], "a"), vec![1, 0, 6]);
        assert_eq!(r("a: | b\nb:\n", &[('a', 5)], "a"), vec![1, 1, 5]);
        assert_eq!(r("V = b c\na: $V # comment\n", &[('a', 1), ('b', 2), ('c', 0)], "a"), vec![1, 0, 3]);
        assert_eq!(r("a: b | c | d", &[], "a"), vec![-1, 1]);
        assert_eq!(r(".PHONY: a | b", &[], "a"), vec![-1, 1]);
        assert_eq!(r("x", &[], "a"), vec![-1, 1]);
        assert_eq!(r("  \n# hi\n a :", &[], "a"), vec![1, 0, 0]);
        assert_eq!(r("A=b:c", &[], "a"), vec![-1, 1]);
        assert_eq!(r("a: b=c", &[], "a"), vec![-1, 1]);
        assert_eq!(r("AB = c", &[], "a"), vec![-1, 1]);
        assert_eq!(r("a: $", &[], "a"), vec![-1, 1]);
        assert_eq!(r("A =\na: $A", &[], "a"), vec![1, 0, 0]);
        assert_eq!(r("A = | b", &[], "a"), vec![-1, 1]);
        assert_eq!(r("A = b\nA = $A c\na: $A\nA = d", &[('b', 1), ('c', 2)], "a"), vec![1, 0, 3]);
        assert_eq!(r("a: b\nb: c\nc:", &[('a', 9), ('b', 9)], "ab"), vec![3, 2, 1, 0, 12, 11]);
        assert_eq!(r(".PHONY: b\na: | b\n", &[('a', 3)], "a"), vec![1, 1, 3]);
        assert_eq!(r(".PHONY:\nq #:\n", &[], "a"), vec![-1, 2]);
        assert_eq!(r("a: b\na: c", &[('c', 1)], "a"), vec![-2, 1, 0]);
        assert_eq!(r("a: c\na: b", &[('c', 1)], "a"), vec![-2, 1, 0]);
        assert_eq!(r("a: b\nb: c", &[], "a"), vec![-2, 2, 1]);
    }
}
