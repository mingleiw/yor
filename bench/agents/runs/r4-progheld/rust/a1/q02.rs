enum Item {
    L(usize),
    Bar,
}

fn trim(s: &[u8]) -> &[u8] {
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

fn parse_words(s: &[u8], vars: &[Option<Vec<usize>>; 26], allow_bar: bool) -> Option<Vec<Item>> {
    let mut out = Vec::new();
    for w in s.split(|&c| c == b' ').filter(|w| !w.is_empty()) {
        if w.len() == 1 && w[0].is_ascii_lowercase() {
            out.push(Item::L((w[0] - b'a') as usize));
        } else if w.len() == 2 && w[0] == b'$' && w[1].is_ascii_uppercase() {
            match &vars[(w[1] - b'A') as usize] {
                Some(ls) => {
                    for &l in ls {
                        out.push(Item::L(l));
                    }
                }
                None => return None,
            }
        } else if allow_bar && w == b"|" {
            out.push(Item::Bar);
        } else {
            return None;
        }
    }
    Some(out)
}

struct Builder {
    phony: [bool; 26],
    has_rule: [bool; 26],
    normal: Vec<Vec<usize>>,
    order: Vec<Vec<usize>>,
    times: Vec<i64>,
    state: [u8; 26],
    clock: i64,
    rebuilt: Vec<i64>,
}

impl Builder {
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
        for &d in &normal {
            self.make(d, x as i64)?;
        }
        for &d in &order {
            self.make(d, x as i64)?;
        }
        let tx = self.times[x];
        let rebuild = self.phony[x] || tx == -1 || normal.iter().any(|&d| self.times[d] > tx);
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
    let text: Vec<u8> = src.iter().map(|&c| c as u8).collect();
    let mut vars: [Option<Vec<usize>>; 26] = Default::default();
    let mut phony = [false; 26];
    let mut has_rule = [false; 26];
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
            let name = trim(&line[..e]);
            if name.len() != 1 || !name[0].is_ascii_uppercase() {
                return vec![-1, lno];
            }
            let items = match parse_words(&line[e + 1..], &vars, false) {
                Some(it) => it,
                None => return vec![-1, lno],
            };
            let letters: Vec<usize> = items
                .iter()
                .filter_map(|it| match it {
                    Item::L(l) => Some(*l),
                    Item::Bar => None,
                })
                .collect();
            vars[(name[0] - b'A') as usize] = Some(letters);
        } else if let Some(c) = colon {
            let t = trim(&line[..c]);
            let items = match parse_words(&line[c + 1..], &vars, true) {
                Some(it) => it,
                None => return vec![-1, lno],
            };
            let bars = items.iter().filter(|it| matches!(it, Item::Bar)).count();
            if t == b".PHONY" {
                if bars > 0 {
                    return vec![-1, lno];
                }
                for it in &items {
                    if let Item::L(l) = it {
                        phony[*l] = true;
                    }
                }
            } else if t.len() == 1 && t[0].is_ascii_lowercase() {
                if bars > 1 {
                    return vec![-1, lno];
                }
                let tg = (t[0] - b'a') as usize;
                has_rule[tg] = true;
                let mut after = false;
                for it in &items {
                    match it {
                        Item::Bar => after = true,
                        Item::L(l) => {
                            if after {
                                order[tg].push(*l);
                            } else {
                                normal[tg].push(*l);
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
    let maxt = times.iter().copied().max().unwrap_or(-1);
    let mut b = Builder {
        phony,
        has_rule,
        normal,
        order,
        times: times.to_vec(),
        state: [0; 26],
        clock: maxt + 1,
        rebuilt: Vec::new(),
    };
    for &g in goals {
        if let Err(e) = b.make(g as usize, -1) {
            return e;
        }
    }
    let mut res = vec![b.rebuilt.len() as i64];
    res.extend(b.rebuilt.iter().copied());
    for &g in goals {
        res.push(b.times[g as usize]);
    }
    res
}
