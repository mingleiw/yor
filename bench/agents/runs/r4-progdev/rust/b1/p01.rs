use std::collections::{HashMap, HashSet};

fn tr(s: &str) -> &str {
    s.trim_matches(' ')
}

fn is_name(s: &str) -> bool {
    let b = s.as_bytes();
    !b.is_empty()
        && !b[0].is_ascii_digit()
        && b.iter().all(|&c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_')
}

fn reg_of(s: &str) -> Option<usize> {
    let b = s.as_bytes();
    if b.len() == 2 && b[0] == b'r' && (b'0'..=b'7').contains(&b[1]) {
        Some((b[1] - b'0') as usize)
    } else {
        None
    }
}

fn is_label_name(s: &str) -> bool {
    is_name(s) && reg_of(s).is_none()
}

fn imm_of(s: &str) -> Option<i64> {
    let b = s.as_bytes();
    let (neg, d) = if !b.is_empty() && b[0] == b'-' { (true, &b[1..]) } else { (false, b) };
    if d.is_empty() || !d.iter().all(|c| c.is_ascii_digit()) {
        return None;
    }
    let mut v: i64 = 0;
    for &c in d {
        v = v * 10 + (c - b'0') as i64;
        if v > 1_000_000_000_000 {
            return None;
        }
    }
    Some(if neg { -v } else { v })
}

#[derive(Clone, Debug)]
enum Tok {
    Reg(usize),
    Imm(i64),
    Lab(String),
}

fn classify(s: &str) -> Option<Tok> {
    if let Some(r) = reg_of(s) {
        return Some(Tok::Reg(r));
    }
    if is_name(s) {
        return Some(Tok::Lab(s.to_string()));
    }
    imm_of(s).map(Tok::Imm)
}

#[derive(Clone, Copy, PartialEq)]
enum K {
    R,
    V,
    L,
}

const K_RV: &[K] = &[K::R, K::V];
const K_VV: &[K] = &[K::V, K::V];
const K_L: &[K] = &[K::L];
const K_V: &[K] = &[K::V];
const K_R: &[K] = &[K::R];
const K_NONE: &[K] = &[];

fn sig(m: &str) -> Option<(u8, &'static [K])> {
    Some(match m {
        "mov" => (0, K_RV),
        "add" => (1, K_RV),
        "sub" => (2, K_RV),
        "mul" => (3, K_RV),
        "div" => (4, K_RV),
        "mod" => (5, K_RV),
        "cmp" => (6, K_VV),
        "jmp" => (7, K_L),
        "jeq" => (8, K_L),
        "jne" => (9, K_L),
        "jlt" => (10, K_L),
        "jgt" => (11, K_L),
        "call" => (12, K_L),
        "ret" => (13, K_NONE),
        "push" => (14, K_V),
        "pop" => (15, K_R),
        "out" => (16, K_V),
        "halt" => (17, K_NONE),
        _ => return None,
    })
}

fn fits(t: &Tok, k: K) -> bool {
    match k {
        K::R => matches!(t, Tok::Reg(_)),
        K::V => matches!(t, Tok::Reg(_) | Tok::Imm(_)),
        K::L => matches!(t, Tok::Lab(_)),
    }
}

struct Line {
    label: Option<String>,
    instr: Option<(String, Vec<String>)>,
}

struct Ins {
    op: u8,
    ops: Vec<Tok>,
    target: usize,
}

fn val(t: &Tok, regs: &[i64; 8]) -> i64 {
    match t {
        Tok::Reg(r) => regs[*r],
        Tok::Imm(v) => *v,
        Tok::Lab(_) => 0,
    }
}

pub fn asm_vm(src: &[i64]) -> Vec<i64> {
    let text: String = src.iter().map(|&c| (c as u8) as char).collect();
    let mut parsed: Vec<Line> = Vec::new();
    for line in text.split('\n') {
        let mut s: &str = line;
        if let Some(p) = s.find(';') {
            s = &s[..p];
        }
        let (label, ins) = match s.find(':') {
            Some(p) => (Some(tr(&s[..p]).to_string()), &s[p + 1..]),
            None => (None, s),
        };
        let ins = tr(ins);
        let instr = if ins.is_empty() {
            None
        } else {
            let (m, rest) = match ins.find(' ') {
                Some(p) => (&ins[..p], tr(&ins[p + 1..])),
                None => (ins, ""),
            };
            let ops: Vec<String> = if rest.is_empty() {
                Vec::new()
            } else {
                rest.split(',').map(|x| tr(x).to_string()).collect()
            };
            Some((m.to_string(), ops))
        };
        parsed.push(Line { label, instr });
    }

    let mut defined: HashSet<String> = HashSet::new();
    for l in &parsed {
        if let Some(lb) = &l.label {
            if is_label_name(lb) {
                defined.insert(lb.clone());
            }
        }
    }

    let mut seen: HashSet<String> = HashSet::new();
    for (i, l) in parsed.iter().enumerate() {
        let mut code = 0i64;
        if let Some(lb) = &l.label {
            if !is_label_name(lb) {
                code = 1;
            } else {
                if seen.contains(lb) {
                    code = 4;
                }
                seen.insert(lb.clone());
            }
        }
        if code == 0 {
            if let Some((m, ops)) = &l.instr {
                match sig(m) {
                    None => code = 2,
                    Some((_, ks)) => {
                        let toks: Option<Vec<Tok>> = ops.iter().map(|p| classify(p)).collect();
                        match toks {
                            None => code = 1,
                            Some(toks) => {
                                if toks.len() != ks.len()
                                    || toks.iter().zip(ks.iter()).any(|(t, k)| !fits(t, *k))
                                {
                                    code = 3;
                                } else if toks
                                    .iter()
                                    .any(|t| matches!(t, Tok::Lab(s) if !defined.contains(s)))
                                {
                                    code = 5;
                                }
                            }
                        }
                    }
                }
            }
        }
        if code != 0 {
            return vec![-1, (i + 1) as i64, code];
        }
    }

    // Addresses
    let mut addr: HashMap<String, usize> = HashMap::new();
    let mut count = 0usize;
    for l in &parsed {
        if let Some(lb) = &l.label {
            addr.entry(lb.clone()).or_insert(count);
        }
        if l.instr.is_some() {
            count += 1;
        }
    }
    let mut prog: Vec<Ins> = Vec::new();
    for l in &parsed {
        if let Some((m, ops)) = &l.instr {
            let (op, _) = sig(m).unwrap();
            let toks: Vec<Tok> = ops.iter().map(|p| classify(p).unwrap()).collect();
            let mut target = 0usize;
            for t in &toks {
                if let Tok::Lab(s) = t {
                    target = addr[s];
                }
            }
            prog.push(Ins { op, ops: toks, target });
        }
    }

    let n = prog.len();
    let mut regs = [0i64; 8];
    let mut flag = 0i64;
    let mut ds: Vec<i64> = Vec::new();
    let mut cs: Vec<usize> = Vec::new();
    let mut out: Vec<i64> = Vec::new();
    let mut pc = 0usize;
    let mut cnt = 0i64;
    let status: i64;
    loop {
        if pc == n {
            status = 0;
            break;
        }
        if cnt == 10000 {
            status = 1;
            break;
        }
        let ins = &prog[pc];
        let mut next = pc + 1;
        let mut fail = 0i64;
        match ins.op {
            0..=5 => {
                let r = match ins.ops[0] {
                    Tok::Reg(r) => r,
                    _ => unreachable!(),
                };
                let a = regs[r];
                let b = val(&ins.ops[1], &regs);
                let res: Result<i64, i64> = match ins.op {
                    0 => Ok(b),
                    1 => a.checked_add(b).ok_or(3),
                    2 => a.checked_sub(b).ok_or(3),
                    3 => a.checked_mul(b).ok_or(3),
                    4 => {
                        if b == 0 {
                            Err(2)
                        } else {
                            a.checked_div(b).ok_or(3)
                        }
                    }
                    _ => {
                        if b == 0 {
                            Err(2)
                        } else {
                            Ok(a.checked_rem(b).unwrap_or(0))
                        }
                    }
                };
                match res {
                    Ok(v) => regs[r] = v,
                    Err(e) => fail = e,
                }
            }
            6 => {
                let a = val(&ins.ops[0], &regs);
                let b = val(&ins.ops[1], &regs);
                flag = if a < b { -1 } else if a > b { 1 } else { 0 };
            }
            7..=11 => {
                let take = match ins.op {
                    7 => true,
                    8 => flag == 0,
                    9 => flag != 0,
                    10 => flag < 0,
                    _ => flag > 0,
                };
                if take {
                    next = ins.target;
                }
            }
            12 => {
                if cs.len() >= 16 {
                    fail = 5;
                } else {
                    cs.push(pc + 1);
                    next = ins.target;
                }
            }
            13 => match cs.pop() {
                Some(a) => next = a,
                None => fail = 5,
            },
            14 => {
                if ds.len() >= 16 {
                    fail = 4;
                } else {
                    ds.push(val(&ins.ops[0], &regs));
                }
            }
            15 => match ds.pop() {
                Some(v) => {
                    if let Tok::Reg(r) = ins.ops[0] {
                        regs[r] = v;
                    }
                }
                None => fail = 4,
            },
            16 => {
                if out.len() >= 30 {
                    fail = 6;
                } else {
                    out.push(val(&ins.ops[0], &regs));
                }
            }
            _ => {}
        }
        if fail != 0 {
            status = fail;
            break;
        }
        cnt += 1;
        if ins.op == 17 {
            status = 0;
            break;
        }
        pc = next;
    }
    let mut res = vec![status, cnt];
    res.extend_from_slice(&regs);
    res.extend(out);
    res
}
