fn roman_of(n: i64) -> String {
    const TH: [&str; 4] = ["", "M", "MM", "MMM"];
    const HU: [&str; 10] = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"];
    const TE: [&str; 10] = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"];
    const ON: [&str; 10] = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];
    let n = n as usize;
    format!("{}{}{}{}", TH[n / 1000], HU[(n / 100) % 10], TE[(n / 10) % 10], ON[n % 10])
}

fn parse_roman(s: &[i64]) -> Option<i64> {
    if s.is_empty() || s.len() > 15 {
        return None;
    }
    let mut st = String::with_capacity(s.len());
    for &c in s {
        match c {
            73 | 86 | 88 | 76 | 67 | 68 | 77 => st.push(c as u8 as char),
            _ => return None,
        }
    }
    (1..=3999i64).find(|&n| roman_of(n) == st)
}

pub fn roman_add(a: &[i64], b: &[i64]) -> Vec<i64> {
    let (x, y) = match (parse_roman(a), parse_roman(b)) {
        (Some(x), Some(y)) => (x, y),
        _ => return Vec::new(),
    };
    let sum = x + y;
    if sum > 3999 {
        return Vec::new();
    }
    roman_of(sum).bytes().map(|b| b as i64).collect()
}
