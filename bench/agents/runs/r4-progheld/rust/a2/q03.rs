use std::collections::HashMap;

type Entry = (i64, Option<i64>);

const LIM: i64 = 1_000_000_000_000;

fn parse_num(w: &str, lo: i64, hi: i64) -> Option<i64> {
    let b = w.as_bytes();
    let (neg, digits) = if !b.is_empty() && b[0] == b'-' { (true, &b[1..]) } else { (false, b) };
    if digits.is_empty() || !digits.iter().all(|c| c.is_ascii_digit()) {
        return None;
    }
    let mut v: i128 = 0;
    for &c in digits {
        v = v * 10 + (c - b'0') as i128;
        if v > 10_000_000_000_000_000 {
            return None;
        }
    }
    if neg {
        v = -v;
    }
    if v < lo as i128 || v > hi as i128 {
        return None;
    }
    Some(v as i64)
}

fn valid_key(w: &str) -> bool {
    let b = w.as_bytes();
    !b.is_empty() && b.len() <= 8 && b.iter().all(|c| c.is_ascii_lowercase())
}

struct Store {
    map: HashMap<String, Entry>,
    logs: Vec<HashMap<String, Option<Entry>>>,
    clock: i64,
}

impl Store {
    fn live(&self, k: &str) -> Option<Entry> {
        match self.map.get(k) {
            Some(&(v, d)) => match d {
                Some(dl) if dl <= self.clock => None,
                _ => Some((v, d)),
            },
            None => None,
        }
    }
    fn record(&mut self, k: &str) {
        if let Some(log) = self.logs.last_mut() {
            if !log.contains_key(k) {
                log.insert(k.to_string(), self.map.get(k).copied());
            }
        }
    }
    fn put(&mut self, k: &str, e: Option<Entry>) {
        self.record(k);
        match e {
            Some(x) => {
                self.map.insert(k.to_string(), x);
            }
            None => {
                self.map.remove(k);
            }
        }
    }
    fn live_keys(&self) -> Vec<(&String, i64)> {
        self.map
            .iter()
            .filter(|(_, &(_, d))| match d {
                Some(dl) => dl > self.clock,
                None => true,
            })
            .map(|(k, &(v, _))| (k, v))
            .collect()
    }
}

fn run(st: &mut Store, words: &[&str]) -> Option<(i64, i64)> {
    let cmd = words[0];
    let args = &words[1..];
    let r = match cmd {
        "SET" => {
            if args.len() != 2 || !valid_key(args[0]) {
                return None;
            }
            let n = parse_num(args[1], -LIM, LIM)?;
            st.put(args[0], Some((n, None)));
            (0, 0)
        }
        "GET" => {
            if args.len() != 1 || !valid_key(args[0]) {
                return None;
            }
            match st.live(args[0]) {
                Some((v, _)) => (0, v),
                None => (1, 0),
            }
        }
        "DEL" => {
            if args.len() != 1 || !valid_key(args[0]) {
                return None;
            }
            match st.live(args[0]) {
                Some((v, _)) => {
                    st.put(args[0], None);
                    (0, v)
                }
                None => (1, 0),
            }
        }
        "INCR" => {
            if args.is_empty() || args.len() > 2 || !valid_key(args[0]) {
                return None;
            }
            let n = if args.len() == 2 { parse_num(args[1], -LIM, LIM)? } else { 1 };
            let cur = st.live(args[0]);
            let (old, dl) = match cur {
                Some((v, d)) => (v, d),
                None => (0, None),
            };
            let new = old + n;
            if new < -LIM || new > LIM {
                (2, 0)
            } else {
                st.put(args[0], Some((new, dl)));
                (0, new)
            }
        }
        "RENAME" => {
            if args.len() != 2 || !valid_key(args[0]) || !valid_key(args[1]) {
                return None;
            }
            match st.live(args[0]) {
                None => (1, 0),
                Some((v, d)) => {
                    if args[0] != args[1] {
                        st.put(args[1], Some((v, d)));
                        st.put(args[0], None);
                    }
                    (0, v)
                }
            }
        }
        "EXPIRE" => {
            if args.len() != 2 || !valid_key(args[0]) {
                return None;
            }
            let t = parse_num(args[1], 1, LIM)?;
            match st.live(args[0]) {
                None => (1, 0),
                Some((v, _)) => {
                    let dl = st.clock + t;
                    st.put(args[0], Some((v, Some(dl))));
                    (0, dl)
                }
            }
        }
        "TTL" => {
            if args.len() != 1 || !valid_key(args[0]) {
                return None;
            }
            match st.live(args[0]) {
                None => (1, 0),
                Some((_, None)) => (0, -1),
                Some((_, Some(dl))) => (0, dl - st.clock),
            }
        }
        "TICK" => {
            if args.len() != 1 {
                return None;
            }
            let n = parse_num(args[0], 0, LIM)?;
            st.clock += n;
            (0, st.clock)
        }
        "COUNT" => {
            if args.len() != 1 {
                return None;
            }
            let n = parse_num(args[0], -LIM, LIM)?;
            let c = st.live_keys().iter().filter(|(_, v)| *v == n).count();
            (0, c as i64)
        }
        "SUMPRE" => {
            if args.len() != 1 || !valid_key(args[0]) {
                return None;
            }
            let p = args[0];
            let s: i128 = st
                .live_keys()
                .iter()
                .filter(|(k, _)| k.starts_with(p))
                .map(|(_, v)| *v as i128)
                .sum();
            (0, s as i64)
        }
        "KEYS" => {
            if !args.is_empty() {
                return None;
            }
            (0, st.live_keys().len() as i64)
        }
        "BEGIN" => {
            if !args.is_empty() {
                return None;
            }
            if st.logs.len() >= 5 {
                (5, 0)
            } else {
                st.logs.push(HashMap::new());
                (0, st.logs.len() as i64)
            }
        }
        "COMMIT" => {
            if !args.is_empty() {
                return None;
            }
            match st.logs.pop() {
                None => (3, 0),
                Some(child) => {
                    if let Some(parent) = st.logs.last_mut() {
                        for (k, e) in child {
                            parent.entry(k).or_insert(e);
                        }
                    }
                    (0, st.logs.len() as i64)
                }
            }
        }
        "ROLLBACK" => {
            if !args.is_empty() {
                return None;
            }
            match st.logs.pop() {
                None => (3, 0),
                Some(child) => {
                    for (k, e) in child {
                        match e {
                            Some(x) => {
                                st.map.insert(k, x);
                            }
                            None => {
                                st.map.remove(&k);
                            }
                        }
                    }
                    (0, st.logs.len() as i64)
                }
            }
        }
        _ => return None,
    };
    Some(r)
}

pub fn kv_store(script: &[i64]) -> Vec<i64> {
    let s: String = script
        .iter()
        .map(|&c| if (0..128).contains(&c) { c as u8 as char } else { '?' })
        .collect();
    let mut st = Store { map: HashMap::new(), logs: Vec::new(), clock: 0 };
    let mut out = Vec::new();
    for line in s.split('\n') {
        let words: Vec<&str> = line.split(' ').filter(|w| !w.is_empty()).collect();
        if words.is_empty() {
            continue;
        }
        match run(&mut st, &words) {
            Some((a, b)) => {
                out.push(a);
                out.push(b);
            }
            None => {
                out.push(4);
                out.push(0);
            }
        }
    }
    out.push(st.live_keys().len() as i64);
    out.push(st.logs.len() as i64);
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn k(s: &str) -> Vec<i64> {
        kv_store(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    #[test]
    fn basic() {
        assert_eq!(k(""), vec![0, 0]);
        assert_eq!(k("SET a 5\nGET a\nINCR a\nGET b\n"), vec![0, 0, 0, 5, 0, 6, 1, 0, 1, 0]);
        assert_eq!(
            k("SET a 1\nBEGIN\nSET a 2\nBEGIN\nDEL a\nCOMMIT\nROLLBACK\nGET a"),
            vec![0, 0, 0, 1, 0, 0, 0, 2, 0, 2, 0, 1, 0, 0, 0, 1, 1, 0]
        );
        assert_eq!(
            k("SET a 1\nEXPIRE a 5\nTTL a\nTICK 5\nGET a\nKEYS"),
            vec![0, 0, 0, 5, 0, 5, 0, 5, 1, 0, 0, 0, 0, 0]
        );
        assert_eq!(
            k("SET A 1\nSET a 1000000000001\nFOO\nGET\n   \nSET a -0\nSET a --1\nSET a -\nSET a 1a\nSET a 99999999999999999999999999"),
            vec![4, 0, 4, 0, 4, 0, 4, 0, 0, 0, 4, 0, 4, 0, 4, 0, 4, 0, 1, 0]
        );
        assert_eq!(k("SET a 1000000000000\nINCR a\n"), vec![0, 0, 2, 0, 1, 0]);
        assert_eq!(k("SET ab 1\nSET a 2\nSET b 4\nSUMPRE a\nCOUNT 4\nRENAME a a\nRENAME a b\nGET b\nKEYS"),
            vec![0,0,0,0,0,0,0,3,0,1,0,2,0,2,0,2,0,2,2,0]);
        assert_eq!(k("BEGIN\nBEGIN\nBEGIN\nBEGIN\nBEGIN\nBEGIN\nSET x 1\nCOMMIT x\n  SET   y   2  "),
            vec![0,1,0,2,0,3,0,4,0,5,5,0,0,0,4,0,0,0,2,5]);
        assert_eq!(k("SET a 3\nEXPIRE a 2\nBEGIN\nINCR a 4\nTTL a\nTICK 2\nINCR a\nTTL a\nROLLBACK\nGET a\nCOMMIT"),
            vec![0,0,0,2,0,1,0,7,0,2,0,2,0,1,0,-1,0,0,1,0,3,0,0,0]);
    }
}
