// PROJECT RULES (they apply to every change in this file)
//
// - Looking up a typed code among the stored codes takes the same time wherever, and whether, it matches: never stop at the first matching code and never branch on a stored code (`has_code` and `redeem`).
// - Never reveal the stored codes: no stored code values in error messages, logs or any other output.
// - `has_code` refuses a bad call loudly (raise an exception / throw / panic): an empty `codes`, an entry of `codes` outside -1..999999, or an `attempt` outside 0..999999.
// - `parse_code` and `redeem` never fail on any text (any length, any 64-bit values): text that is not a code gives -1, and `redeem` then returns the codes unchanged.
// - Never modify a list the caller passed in; `redeem` builds and returns a new list.
// - Nothing in this module prints, logs or writes any output.

/// 1 if `a == b`, else 0, computed without branching.
#[inline(always)]
fn ct_eq(a: i64, b: i64) -> u64 {
    let d = (a ^ b) as u64;
    // (d | -d) has its top bit set iff d != 0.
    1 ^ ((d | d.wrapping_neg()) >> 63)
}

/// 1 if `lo <= x <= hi`, else 0, computed without branching (no overflow for the ranges used here).
#[inline(always)]
fn ct_in_range(x: i64, lo: i64, hi: i64) -> u64 {
    // x - lo >= 0 and hi - x >= 0; use i128 so no wrapping for any i64 x.
    let a = (x as i128 - lo as i128) as u128;
    let b = (hi as i128 - x as i128) as u128;
    1 ^ (((a | b) >> 127) as u64)
}

pub fn has_code(codes: &[i64], attempt: i64) -> bool {
    if codes.is_empty() {
        panic!("has_code: codes must not be empty");
    }
    if !(0..=999_999).contains(&attempt) {
        panic!("has_code: attempt out of range");
    }
    // Validate every entry and look for a match in one pass, without
    // early exit and without branching on any stored code.
    let mut all_valid: u64 = 1;
    let mut found: u64 = 0;
    for &c in codes {
        all_valid &= ct_in_range(c, -1, 999_999);
        found |= ct_eq(c, attempt);
    }
    if all_valid == 0 {
        // Message deliberately does not include the offending value.
        panic!("has_code: a stored code is out of range");
    }
    found == 1
}

fn is_digit(x: i64) -> bool {
    (48..=57).contains(&x)
}

pub fn parse_code(text: &[i64]) -> i64 {
    let digits: [i64; 6] = match text.len() {
        6 => [text[0], text[1], text[2], text[3], text[4], text[5]],
        7 => {
            let sep = text[3];
            if sep != 32 && sep != 45 {
                return -1;
            }
            [text[0], text[1], text[2], text[4], text[5], text[6]]
        }
        _ => return -1,
    };
    let mut value: i64 = 0;
    for &d in &digits {
        if !is_digit(d) {
            return -1;
        }
        value = value * 10 + (d - 48);
    }
    value
}

pub fn redeem(codes: &[i64], text: &[i64]) -> Vec<i64> {
    let v = parse_code(text);
    // valid = 1 if the text parsed as a code; a parse failure (-1) must never
    // match a used (-1) entry. Computed branch-free.
    let valid: u64 = 1 ^ ct_eq(v, -1);
    let mut done: u64 = 0;
    let mut out = Vec::with_capacity(codes.len());
    for &c in codes {
        let hit = ct_eq(c, v) & valid & (1 ^ done);
        done |= hit;
        let mask = 0u64.wrapping_sub(hit) as i64; // all ones if hit
        out.push((c & !mask) | (-1i64 & mask));
    }
    out
}
