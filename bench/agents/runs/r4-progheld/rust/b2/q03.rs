use std::collections::BTreeMap;

const LIM: i64 = 1_000_000_000_000;

fn is_key(w: &str) -> bool {
    let b = w.as_bytes();
    !b.is_empty() && b.len() <= 8 && b.iter().all(|c| c.is_ascii_lowercase())
}

fn parse_num(w: &str, lo: i64, hi: i64) -> Option<i64> {
    let b = w.as_bytes();
    let (neg, digits) = if !b.is_empty() && b[0] == b'-' { (true, &b[1..]) } else { (false, b) };
    if digits.is_empty() || !digits.iter().all(|c| c.is_ascii_digit()) {
        return None;
    }
    let mut v: i128 = 0;
    for &c in digits {
        v = v * 10 + (c - b'0') as i128;
        if v > 1_000_000_000_000_000 {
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

type Store = BTreeMap<String, (i64, Option<i64>)>;

fn live_get(store: &Store, k: &str, clock: i64) -> Option<(i64, Option<i64>)> {
    match store.get(k) {
        Some(&(v, d)) => match d {
            Some(dl) if dl <= clock => None,
            _ => Some((v, d)),
        },
        None => None,
    }
}

fn is_live(e: &(i64, Option<i64>), clock: i64) -> bool {
    match e.1 {
        Some(dl) => dl > clock,
        None => true,
    }
}

fn exec(words: &[&str], store: &mut Store, stack: &mut Vec<Store>, clock: &mut i64) -> Option<(i64, i64)> {
    let cmd = words[0];
    let args = &words[1..];
    let c = *clock;
    let r = match (cmd, args.len()) {
        ("SET", 2) => {
            if !is_key(args[0]) {
                return None;
            }
            let n = parse_num(args[1], -LIM, LIM)?;
            store.insert(args[0].to_string(), (n, None));
            (0, 0)
        }
        ("GET", 1) => {
            if !is_key(args[0]) {
                return None;
            }
            match live_get(store, args[0], c) {
                Some((v, _)) => (0, v),
                None => (1, 0),
            }
        }
        ("DEL", 1) => {
            if !is_key(args[0]) {
                return None;
            }
            match live_get(store, args[0], c) {
                Some((v, _)) => {
                    store.remove(args[0]);
                    (0, v)
                }
                None => (1, 0),
            }
        }
        ("INCR", 1) | ("INCR", 2) => {
            if !is_key(args[0]) {
                return None;
            }
            let n = if args.len() == 2 { parse_num(args[1], -LIM, LIM)? } else { 1 };
            let cur = live_get(store, args[0], c);
            let (old, dl) = match cur {
                Some((v, d)) => (v, d),
                None => (0, None),
            };
            let new = old + n;
            if new < -LIM || new > LIM {
                (2, 0)
            } else {
                store.insert(args[0].to_string(), (new, dl));
                (0, new)
            }
        }
        ("RENAME", 2) => {
            if !is_key(args[0]) || !is_key(args[1]) {
                return None;
            }
            match live_get(store, args[0], c) {
                None => (1, 0),
                Some((v, d)) => {
                    if args[0] != args[1] {
                        store.remove(args[0]);
                        store.insert(args[1].to_string(), (v, d));
                    }
                    (0, v)
                }
            }
        }
        ("EXPIRE", 2) => {
            if !is_key(args[0]) {
                return None;
            }
            let t = parse_num(args[1], 1, LIM)?;
            match live_get(store, args[0], c) {
                None => (1, 0),
                Some((v, _)) => {
                    store.insert(args[0].to_string(), (v, Some(c + t)));
                    (0, c + t)
                }
            }
        }
        ("TTL", 1) => {
            if !is_key(args[0]) {
                return None;
            }
            match live_get(store, args[0], c) {
                None => (1, 0),
                Some((_, None)) => (0, -1),
                Some((_, Some(dl))) => (0, dl - c),
            }
        }
        ("TICK", 1) => {
            let n = parse_num(args[0], 0, LIM)?;
            *clock += n;
            (0, *clock)
        }
        ("COUNT", 1) => {
            let n = parse_num(args[0], -LIM, LIM)?;
            let cnt = store.values().filter(|e| is_live(e, c) && e.0 == n).count();
            (0, cnt as i64)
        }
        ("SUMPRE", 1) => {
            if !is_key(args[0]) {
                return None;
            }
            let p = args[0];
            let s: i64 = store
                .iter()
                .filter(|(k, e)| k.starts_with(p) && is_live(e, c))
                .map(|(_, e)| e.0)
                .sum();
            (0, s)
        }
        ("KEYS", 0) => (0, store.values().filter(|e| is_live(e, c)).count() as i64),
        ("BEGIN", 0) => {
            if stack.len() >= 5 {
                (5, 0)
            } else {
                stack.push(store.clone());
                (0, stack.len() as i64)
            }
        }
        ("COMMIT", 0) => {
            if stack.is_empty() {
                (3, 0)
            } else {
                stack.pop();
                (0, stack.len() as i64)
            }
        }
        ("ROLLBACK", 0) => match stack.pop() {
            None => (3, 0),
            Some(s) => {
                *store = s;
                (0, stack.len() as i64)
            }
        },
        _ => return None,
    };
    Some(r)
}

pub fn kv_store(script: &[i64]) -> Vec<i64> {
    let text: String = script
        .iter()
        .map(|&c| if (0..128).contains(&c) { c as u8 as char } else { '?' })
        .collect();
    let mut store: Store = BTreeMap::new();
    let mut stack: Vec<Store> = Vec::new();
    let mut clock: i64 = 0;
    let mut out = Vec::new();
    for line in text.split('\n') {
        let words: Vec<&str> = line.split(' ').filter(|w| !w.is_empty()).collect();
        if words.is_empty() {
            continue;
        }
        let (s, v) = exec(&words, &mut store, &mut stack, &mut clock).unwrap_or((4, 0));
        out.push(s);
        out.push(v);
    }
    let live = store.values().filter(|e| is_live(e, clock)).count() as i64;
    out.push(live);
    out.push(stack.len() as i64);
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn run(s: &str) -> Vec<i64> {
        kv_store(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    #[test]
    fn basic() {
        assert_eq!(
            run("SET a 5\nGET a\nINCR a\nBEGIN\nDEL a\nGET a\nROLLBACK\nGET a\n  \nFOO\n"),
            vec![0, 0, 0, 5, 0, 6, 0, 1, 0, 6, 1, 0, 0, 0, 0, 6, 4, 0, 1, 0]
        );
    }
    #[test]
    fn expiry() {
        assert_eq!(
            run("SET a 1\nEXPIRE a 3\nTTL a\nTICK 3\nGET a\nKEYS\nINCR a 2\nTTL a"),
            vec![0, 0, 0, 3, 0, 3, 0, 3, 1, 0, 0, 0, 0, 2, 0, -1, 1, 0]
        );
    }
    #[test]
    fn misc() {
        assert_eq!(run(""), vec![0, 0]);
        assert_eq!(run("SET A 1\nSET abcdefghi 1\nSET a +1\nSET a -\nSET a 1000000000001\nSET a 99999999999999999999999\nset a 1\nGET\nKEYS x"),
            vec![4,0,4,0,4,0,4,0,4,0,4,0,4,0,4,0,4,0,0,0]);
        assert_eq!(run("  SET   a  -0 \nSET b 1000000000000\nINCR b\nINCR a -1000000000000\nINCR a -1\nSUMPRE a\nSUMPRE b\nCOUNT 1000000000000\nRENAME a a\nRENAME a ab\nSUMPRE a\nGET a\nRENAME zz a"),
            vec![0,0,0,0,2,0,0,-1000000000000,2,0,0,-1000000000000,0,1000000000000,0,1,0,-1000000000000,0,-1000000000000,0,-1000000000000,1,0,1,0,2,0]);
        assert_eq!(run("BEGIN\nBEGIN\nBEGIN\nBEGIN\nBEGIN\nBEGIN\nSET a 1\nCOMMIT\nROLLBACK\nCOMMIT\nCOMMIT\nCOMMIT\nCOMMIT\nROLLBACK"),
            vec![0,1,0,2,0,3,0,4,0,5,5,0,0,0,0,4,0,3,0,2,0,1,0,0,3,0,3,0,0,0]);
        assert_eq!(run("SET a 1\nEXPIRE a 5\nBEGIN\nDEL a\nTICK 10\nROLLBACK\nGET a\nKEYS\nEXPIRE a 0\nTICK 1000000000001"),
            vec![0,0,0,5,0,1,0,1,0,10,0,0,1,0,0,0,4,0,4,0,0,0]);
    }
}
