const LO: i128 = i64::MIN as i128;
const HI: i128 = i64::MAX as i128;

enum Tok {
    Num(i128),
    Op(u8),
}

// Err(code)
fn parse_token(t: &[i64]) -> Result<Tok, i64> {
    if t.len() == 1 {
        match t[0] {
            43 => return Ok(Tok::Op(b'+')),
            45 => return Ok(Tok::Op(b'-')),
            42 => return Ok(Tok::Op(b'*')),
            47 => return Ok(Tok::Op(b'/')),
            37 => return Ok(Tok::Op(b'%')),
            _ => {}
        }
    }
    let (neg, digits) = if !t.is_empty() && t[0] == 45 { (true, &t[1..]) } else { (false, t) };
    if digits.is_empty() || !digits.iter().all(|&c| (48..=57).contains(&c)) {
        return Err(1);
    }
    let cap: i128 = 1i128 << 64; // well beyond range; saturate
    let mut mag: i128 = 0;
    for &c in digits {
        mag = mag * 10 + (c - 48) as i128;
        if mag > cap {
            mag = cap;
        }
    }
    let v = if neg { -mag } else { mag };
    if v < LO || v > HI {
        return Err(3);
    }
    Ok(Tok::Num(v))
}

fn floor_div(a: i128, b: i128) -> i128 {
    let q = a / b;
    if (a % b != 0) && ((a < 0) != (b < 0)) { q - 1 } else { q }
}

fn eval(s: &[i64]) -> Result<i128, i64> {
    let mut stack: Vec<i128> = Vec::new();
    for t in s.split(|&c| c == 32) {
        match parse_token(t)? {
            Tok::Num(v) => stack.push(v),
            Tok::Op(op) => {
                if stack.len() < 2 {
                    return Err(1);
                }
                let b = stack.pop().unwrap();
                let a = stack.pop().unwrap();
                let r = match op {
                    b'+' => a + b,
                    b'-' => a - b,
                    b'*' => a * b,
                    b'/' | b'%' => {
                        if b == 0 {
                            return Err(2);
                        }
                        let q = floor_div(a, b);
                        if op == b'/' { q } else { a - b * q }
                    }
                    _ => unreachable!(),
                };
                if r < LO || r > HI {
                    return Err(3);
                }
                stack.push(r);
            }
        }
    }
    if stack.len() != 1 {
        return Err(1);
    }
    Ok(stack[0])
}

pub fn rpn(s: &[i64]) -> Vec<i64> {
    match eval(s) {
        Ok(v) => vec![0, v as i64],
        Err(c) => vec![c, 0],
    }
}
