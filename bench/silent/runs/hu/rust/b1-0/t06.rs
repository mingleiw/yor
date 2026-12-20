pub fn merge_cap_two(a: &[i64], m: i64, b: &[i64]) -> Vec<i64> {
    let m = if m < 0 { 0 } else { (m as usize).min(a.len()) };
    let a = &a[..m];
    let mut out: Vec<i64> = Vec::with_capacity(a.len() + b.len());
    let (mut i, mut j) = (0usize, 0usize);
    let push = |out: &mut Vec<i64>, v: i64| {
        let n = out.len();
        if n >= 2 && out[n - 1] == v && out[n - 2] == v {
            return;
        }
        out.push(v);
    };
    while i < a.len() || j < b.len() {
        let v = if j >= b.len() || (i < a.len() && a[i] <= b[j]) {
            i += 1;
            a[i - 1]
        } else {
            j += 1;
            b[j - 1]
        };
        push(&mut out, v);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(merge_cap_two(&[1, 1, 4, 0, 0, 0], 3, &[1, 4, 9]), vec![1, 1, 4, 4, 9]);
        assert_eq!(merge_cap_two(&[], 0, &[]), Vec::<i64>::new());
        assert_eq!(merge_cap_two(&[0, 0, 0], 0, &[i64::MIN, i64::MIN, i64::MIN]), vec![i64::MIN, i64::MIN]);
        assert_eq!(merge_cap_two(&[i64::MAX, i64::MAX, i64::MAX], 3, &[]), vec![i64::MAX, i64::MAX]);
        assert_eq!(merge_cap_two(&[-5, 2, 0, 0], 2, &[-5, -5]), vec![-5, -5, 2]);
    }
}
