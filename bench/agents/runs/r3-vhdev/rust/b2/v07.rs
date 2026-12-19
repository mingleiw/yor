#[derive(Clone, Copy, Default)]
struct Acct {
    open: bool,
    bal: i128,
    wcount: i64,
    wtotal: i128,
    frozen: bool,
}

pub fn ledger(ops: &[i64]) -> Vec<i64> {
    // Split into commands first.
    let mut cmds: Vec<&[i64]> = Vec::new();
    let mut i = 0usize;
    while i < ops.len() {
        let argc = match ops[i] {
            1 => 1,
            2 => 2,
            3 => 2,
            4 => 3,
            5 => 1,
            6 => 0,
            _ => return vec![-1],
        };
        if i + argc >= ops.len() {
            return vec![-1];
        }
        cmds.push(&ops[i..i + 1 + argc]);
        i += 1 + argc;
    }
    let mut acc = [Acct::default(); 10];
    let valid = |a: i64| (1..=9).contains(&a);
    let mut out: Vec<i64> = Vec::new();
    for c in cmds {
        let code: i64 = match c[0] {
            1 => {
                let a = c[1];
                if !valid(a) {
                    1
                } else if acc[a as usize].open {
                    2
                } else {
                    acc[a as usize] = Acct { open: true, ..Acct::default() };
                    0
                }
            }
            2 => {
                let (a, x) = (c[1], c[2]);
                if !valid(a) {
                    1
                } else if !acc[a as usize].open {
                    3
                } else if x <= 0 {
                    4
                } else {
                    acc[a as usize].bal += x as i128;
                    0
                }
            }
            3 => {
                let (a, x) = (c[1], c[2]);
                if !valid(a) {
                    1
                } else {
                    let ac = &mut acc[a as usize];
                    let x = x as i128;
                    let fee: i128 = if ac.wcount >= 3 { 2 } else { 0 };
                    if !ac.open {
                        3
                    } else if x <= 0 {
                        4
                    } else if ac.frozen {
                        5
                    } else if ac.wtotal + x > 500 {
                        6
                    } else if ac.bal - x - fee < -100 {
                        7
                    } else {
                        ac.bal -= x + fee;
                        ac.wcount += 1;
                        ac.wtotal += x;
                        0
                    }
                }
            }
            4 => {
                let (a, b, x) = (c[1], c[2], c[3]);
                if !valid(a) || !valid(b) {
                    1
                } else if a == b {
                    8
                } else if !acc[a as usize].open || !acc[b as usize].open {
                    3
                } else if x <= 0 {
                    4
                } else if acc[a as usize].frozen {
                    5
                } else if acc[a as usize].bal - (x as i128) < 0 {
                    7
                } else {
                    acc[a as usize].bal -= x as i128;
                    acc[b as usize].bal += x as i128;
                    0
                }
            }
            5 => {
                let a = c[1];
                if !valid(a) {
                    1
                } else if !acc[a as usize].open {
                    3
                } else if acc[a as usize].bal != 0 {
                    9
                } else {
                    acc[a as usize].open = false;
                    0
                }
            }
            _ => {
                for k in 1..=9 {
                    let ac = &mut acc[k];
                    if !ac.open {
                        continue;
                    }
                    if ac.bal < 0 {
                        let neg = -ac.bal;
                        let charge = (neg + 9) / 10;
                        ac.bal -= charge;
                    } else if ac.bal >= 1000 {
                        ac.bal += ac.bal / 1000;
                    }
                    if ac.bal < -100 {
                        ac.frozen = true;
                    } else if ac.bal >= 0 {
                        ac.frozen = false;
                    }
                    ac.wcount = 0;
                    ac.wtotal = 0;
                }
                0
            }
        };
        out.push(code);
    }
    for k in 1..=9 {
        let b = if acc[k].open { acc[k].bal } else { 0 };
        out.push(b as i64);
    }
    out
}
