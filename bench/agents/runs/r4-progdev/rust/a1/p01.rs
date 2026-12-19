// Task p01: asm_vm

#[derive(Clone, Copy, PartialEq)]
enum Opd {
    Reg(usize),
    Imm(i64),
    Addr(usize),
}

enum Piece {
    Reg(usize),
    Imm(i64),
    Lab(Vec<u8>),
}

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

fn is_name(s: &[u8]) -> bool {
    if s.is_empty() || s[0].is_ascii_digit() {
        return false;
    }
    s.iter()
        .all(|&c| c.is_ascii_lowercase() || c.is_ascii_digit() || c == b'_')
}

fn reg_of(s: &[u8]) -> Option<usize> {
    if s.len() == 2 && s[0] == b'r' && (b'0'..=b'7').contains(&s[1]) {
        Some((s[1] - b'0') as usize)
    } else {
        None
    }
}

fn parse_imm(s: &[u8]) -> Option<i64> {
    let (neg, digits) = if !s.is_empty() && s[0] == b'-' {
        (true, &s[1..])
    } else {
        (false, s)
    };
    if digits.is_empty() || !digits.iter().all(|c| c.is_ascii_digit()) {
        return None;
    }
    const LIM: i64 = 1_000_000_000_000;
    let mut v: i64 = 0;
    for &c in digits {
        v = v * 10 + (c - b'0') as i64;
        if v > LIM {
            v = LIM + 1; // saturate (stays small enough to not overflow)
        }
    }
    if v > LIM {
        return None;
    }
    Some(if neg { -v } else { v })
}

fn classify(p: &[u8]) -> Option<Piece> {
    if let Some(r) = reg_of(p) {
        return Some(Piece::Reg(r));
    }
    if is_name(p) {
        return Some(Piece::Lab(p.to_vec()));
    }
    parse_imm(p).map(Piece::Imm)
}

fn signature(m: &[u8]) -> Option<&'static [u8]> {
    match m {
        b"mov" | b"add" | b"sub" | b"mul" | b"div" | b"mod" => Some(b"RV"),
        b"cmp" => Some(b"VV"),
        b"jmp" | b"jeq" | b"jne" | b"jlt" | b"jgt" | b"call" => Some(b"L"),
        b"ret" | b"halt" => Some(b""),
        b"push" | b"out" => Some(b"V"),
        b"pop" => Some(b"R"),
        _ => None,
    }
}

struct Line {
    label: Option<Vec<u8>>,
    instr: Option<(Vec<u8>, Vec<Vec<u8>>)>,
}

fn parse_line(raw: &[u8]) -> Line {
    let no_comment = match raw.iter().position(|&c| c == b';') {
        Some(p) => &raw[..p],
        None => raw,
    };
    let (label, ipart) = match no_comment.iter().position(|&c| c == b':') {
        Some(p) => (Some(trim_sp(&no_comment[..p]).to_vec()), &no_comment[p + 1..]),
        None => (None, no_comment),
    };
    let ipart = trim_sp(ipart);
    let instr = if ipart.is_empty() {
        None
    } else {
        let (mn, rest) = match ipart.iter().position(|&c| c == b' ') {
            Some(p) => (&ipart[..p], &ipart[p + 1..]),
            None => (ipart, &ipart[ipart.len()..]),
        };
        let ops = trim_sp(rest);
        let pieces: Vec<Vec<u8>> = if ops.is_empty() {
            Vec::new()
        } else {
            ops.split(|&c| c == b',').map(|p| trim_sp(p).to_vec()).collect()
        };
        Some((mn.to_vec(), pieces))
    };
    Line { label, instr }
}

pub fn asm_vm(src: &[i64]) -> Vec<i64> {
    let bytes: Vec<u8> = src.iter().map(|&c| c as u8).collect();
    let lines: Vec<Line> = bytes.split(|&c| c == b'\n').map(parse_line).collect();

    // Defined labels and their addresses (address = instructions on earlier lines).
    let mut defined: Vec<(Vec<u8>, usize)> = Vec::new();
    {
        let mut count = 0usize;
        for ln in &lines {
            if let Some(l) = &ln.label {
                if is_name(l) && reg_of(l).is_none() && !defined.iter().any(|(n, _)| n == l) {
                    defined.push((l.clone(), count));
                }
            }
            if ln.instr.is_some() {
                count += 1;
            }
        }
    }
    let lookup = |n: &[u8]| defined.iter().find(|(d, _)| d.as_slice() == n).map(|(_, a)| *a);

    let mut seen: Vec<Vec<u8>> = Vec::new();
    let mut prog: Vec<(Vec<u8>, Vec<Opd>)> = Vec::new();
    for (i, ln) in lines.iter().enumerate() {
        let lno = (i + 1) as i64;
        let err = |e: i64| vec![-1, lno, e];
        if let Some(l) = &ln.label {
            if !is_name(l) || reg_of(l).is_some() {
                return err(1);
            }
            if seen.iter().any(|s| s == l) {
                return err(4);
            }
            seen.push(l.clone());
        }
        if let Some((mn, pieces)) = &ln.instr {
            let sig = match signature(mn) {
                Some(s) => s,
                None => return err(2),
            };
            let mut ps = Vec::new();
            for p in pieces {
                match classify(p) {
                    Some(x) => ps.push(x),
                    None => return err(1),
                }
            }
            if ps.len() != sig.len() {
                return err(3);
            }
            for (k, p) in sig.iter().zip(ps.iter()) {
                let ok = match (k, p) {
                    (b'R', Piece::Reg(_)) => true,
                    (b'V', Piece::Reg(_)) | (b'V', Piece::Imm(_)) => true,
                    (b'L', Piece::Lab(_)) => true,
                    _ => false,
                };
                if !ok {
                    return err(3);
                }
            }
            let mut ops = Vec::new();
            for p in &ps {
                match p {
                    Piece::Reg(r) => ops.push(Opd::Reg(*r)),
                    Piece::Imm(v) => ops.push(Opd::Imm(*v)),
                    Piece::Lab(n) => match lookup(n) {
                        Some(a) => ops.push(Opd::Addr(a)),
                        None => return err(5),
                    },
                }
            }
            prog.push((mn.clone(), ops));
        }
    }

    // Run.
    let mut regs = [0i64; 8];
    let mut flag: i64 = 0;
    let mut ds: Vec<i64> = Vec::new();
    let mut cs: Vec<usize> = Vec::new();
    let mut out: Vec<i64> = Vec::new();
    let mut pc = 0usize;
    let mut n: i64 = 0;
    let status: i64;
    let val = |o: Opd, regs: &[i64; 8]| -> i64 {
        match o {
            Opd::Reg(r) => regs[r],
            Opd::Imm(v) => v,
            Opd::Addr(a) => a as i64,
        }
    };
    let reg = |o: Opd| -> usize {
        match o {
            Opd::Reg(r) => r,
            _ => unreachable!(),
        }
    };
    let addr = |o: Opd| -> usize {
        match o {
            Opd::Addr(a) => a,
            _ => unreachable!(),
        }
    };
    loop {
        if pc == prog.len() {
            status = 0;
            break;
        }
        if n == 10000 {
            status = 1;
            break;
        }
        let (mn, ops) = &prog[pc];
        let mut next = pc + 1;
        let mut fail = 0i64;
        let mut halted = false;
        match mn.as_slice() {
            b"mov" => {
                let v = val(ops[1], &regs);
                regs[reg(ops[0])] = v;
            }
            b"add" | b"sub" | b"mul" | b"div" | b"mod" => {
                let r = reg(ops[0]);
                let a = regs[r];
                let b = val(ops[1], &regs);
                let res = match mn.as_slice() {
                    b"add" => a.checked_add(b).ok_or(3),
                    b"sub" => a.checked_sub(b).ok_or(3),
                    b"mul" => a.checked_mul(b).ok_or(3),
                    b"div" => {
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
                            Ok(a.wrapping_rem(b))
                        }
                    }
                };
                match res {
                    Ok(v) => regs[r] = v,
                    Err(e) => fail = e,
                }
            }
            b"cmp" => {
                let a = val(ops[0], &regs);
                let b = val(ops[1], &regs);
                flag = if a < b {
                    -1
                } else if a > b {
                    1
                } else {
                    0
                };
            }
            b"jmp" => next = addr(ops[0]),
            b"jeq" => {
                if flag == 0 {
                    next = addr(ops[0])
                }
            }
            b"jne" => {
                if flag != 0 {
                    next = addr(ops[0])
                }
            }
            b"jlt" => {
                if flag < 0 {
                    next = addr(ops[0])
                }
            }
            b"jgt" => {
                if flag > 0 {
                    next = addr(ops[0])
                }
            }
            b"call" => {
                if cs.len() >= 16 {
                    fail = 5;
                } else {
                    cs.push(pc + 1);
                    next = addr(ops[0]);
                }
            }
            b"ret" => match cs.pop() {
                Some(a) => next = a,
                None => fail = 5,
            },
            b"push" => {
                if ds.len() >= 16 {
                    fail = 4;
                } else {
                    ds.push(val(ops[0], &regs));
                }
            }
            b"pop" => match ds.pop() {
                Some(v) => regs[reg(ops[0])] = v,
                None => fail = 4,
            },
            b"out" => {
                if out.len() >= 30 {
                    fail = 6;
                } else {
                    out.push(val(ops[0], &regs));
                }
            }
            b"halt" => halted = true,
            _ => unreachable!(),
        }
        if fail != 0 {
            status = fail;
            break;
        }
        n += 1;
        if halted {
            status = 0;
            break;
        }
        pc = next;
    }
    let mut res = vec![status, n];
    res.extend_from_slice(&regs);
    res.extend(out);
    res
}

#[cfg(test)]
mod tests {
    use super::*;
    fn run(s: &str) -> Vec<i64> {
        asm_vm(&s.bytes().map(|b| b as i64).collect::<Vec<_>>())
    }
    fn st(s: i64, n: i64, r: [i64; 8], o: &[i64]) -> Vec<i64> {
        let mut v = vec![s, n];
        v.extend_from_slice(&r);
        v.extend_from_slice(o);
        v
    }
    #[test]
    fn basics() {
        assert_eq!(run(""), st(0, 0, [0; 8], &[]));
        assert_eq!(run("mov r0, 5\nout r0\nhalt"), st(0, 3, [5, 0, 0, 0, 0, 0, 0, 0], &[5]));
        assert_eq!(
            run("mov r1,3\nloop: out r1\nsub r1,1\ncmp r1,0\njgt loop"),
            st(0, 13, [0; 8], &[3, 2, 1])
        );
        assert_eq!(run("a: jmp a"), st(1, 10000, [0; 8], &[]));
        assert_eq!(run("div r0,0"), st(2, 0, [0; 8], &[]));
        assert_eq!(run("mod r0,0"), st(2, 0, [0; 8], &[]));
        assert_eq!(
            run("mov r0,1000000000000\nmul r0,r0"),
            st(3, 1, [1000000000000, 0, 0, 0, 0, 0, 0, 0], &[])
        );
        assert_eq!(run("ret"), st(5, 0, [0; 8], &[]));
        assert_eq!(run("pop r3"), st(4, 0, [0; 8], &[]));
        assert_eq!(run("jmp end\nend:"), st(0, 1, [0; 8], &[]));
        assert_eq!(run("mov r0, 1 ; hello: x"), st(0, 1, [1, 0, 0, 0, 0, 0, 0, 0], &[]));
        assert_eq!(run("mov r0,-0007\nmod r0,2"), st(0, 2, [-1, 0, 0, 0, 0, 0, 0, 0], &[]));
        assert_eq!(
            run("call f\nhalt\nf: mov r2, 9\nret"),
            st(0, 4, [0, 0, 9, 0, 0, 0, 0, 0], &[])
        );
        assert_eq!(run("f: call f"), st(5, 16, [0; 8], &[]));
        assert_eq!(run("f: push 1\njmp f"), st(4, 32, [0; 8], &[]));
    }
    #[test]
    fn min_div() {
        // build -2^63: mov r0,-1000000000000 ... use mul then sub
        let p = "mov r0,-4611686018427387904\n"; // out of imm range -> error
        assert_eq!(run(p), vec![-1, 1, 1]);
        let p = "mov r0,-1000000000000\nmov r1,r0\nmul r0,9223372\nsub r0,36854775808\nmov r1,r0\nmod r1,-1\ndiv r0,-1";
        // -1e12*9223372 = -9223372000000000000; minus 36854775808 = -9223372036854775808
        let res = run(p);
        assert_eq!(res[0], 3);
        assert_eq!(res[1], 6);
        assert_eq!(res[2], i64::MIN);
        assert_eq!(res[3], 0);
    }
    #[test]
    fn errors() {
        assert_eq!(run("foo: mov r0,1\nfoo: halt"), vec![-1, 2, 4]);
        assert_eq!(run("bad x"), vec![-1, 1, 2]);
        assert_eq!(run("mov r0"), vec![-1, 1, 3]);
        assert_eq!(run("jmp nowhere"), vec![-1, 1, 5]);
        assert_eq!(run("r0: halt"), vec![-1, 1, 1]);
        assert_eq!(run(": halt"), vec![-1, 1, 1]);
        assert_eq!(run("mov r0, 1x"), vec![-1, 1, 1]);
        assert_eq!(run("mov r0,"), vec![-1, 1, 1]);
        assert_eq!(run("1a: foo"), vec![-1, 1, 1]);
        assert_eq!(run("halt\nmov r0, x\nx:"), vec![-1, 2, 3]);
        assert_eq!(run("ret 1x"), vec![-1, 1, 1]);
        assert_eq!(run("ret x"), vec![-1, 1, 3]);
        assert_eq!(run("Mov r0,1"), vec![-1, 1, 2]);
        assert_eq!(run("mov r0,1000000000001"), vec![-1, 1, 1]);
        assert_eq!(run("mov r0,-1000000000000"), st(0, 1, [-1000000000000, 0, 0, 0, 0, 0, 0, 0], &[]));
        assert_eq!(run("jmp r8\nr8: halt"), st(0, 2, [0; 8], &[]));
        assert_eq!(run("x: bad\nx: halt"), vec![-1, 1, 2]);
        assert_eq!(run("halt\njmp y\ny: zz"), vec![-1, 3, 2]);
        assert_eq!(run("halt\njmp y\nr9x: y: halt"), vec![-1, 2, 5]);
    }
}
