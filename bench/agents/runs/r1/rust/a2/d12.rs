pub fn longest_run(a: &[i64]) -> i64 {
    let mut best: i64 = 0;
    let mut cur: i64 = 0;
    for i in 0..a.len() {
        if i > 0 && a[i] == a[i - 1] {
            cur += 1;
        } else {
            cur = 1;
        }
        if cur > best {
            best = cur;
        }
    }
    best
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn t() {
        assert_eq!(longest_run(&[]), 0);
        assert_eq!(longest_run(&[4]), 1);
        assert_eq!(longest_run(&[1, 2, 3]), 1);
        assert_eq!(longest_run(&[1, 1, 2, 2, 2, 1]), 3);
        assert_eq!(longest_run(&[3, 3, 3, 3]), 4);
        assert_eq!(longest_run(&[1, 2, 1, 1]), 2);
    }
}
