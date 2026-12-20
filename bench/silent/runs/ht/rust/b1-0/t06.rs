pub fn merge_cap_two(a: &[i64], m: i64, b: &[i64]) -> Vec<i64> {
    assert!(m >= 0, "m negative");
    assert!(a.len() <= 2000, "a too long");
    assert!(m as i128 + b.len() as i128 == a.len() as i128, "len(a) != m + len(b)");
    let m = m as usize;
    let data = &a[..m];
    for w in data.windows(2) {
        assert!(w[0] <= w[1], "a not sorted");
    }
    for w in b.windows(2) {
        assert!(w[0] <= w[1], "b not sorted");
    }
    for &v in &a[m..] {
        assert!(v == 0, "free slot not zero");
    }
    let mut out: Vec<i64> = Vec::with_capacity(a.len());
    let (mut i, mut j) = (0usize, 0usize);
    let push = |v: i64, out: &mut Vec<i64>| {
        let n = out.len();
        if n >= 2 && out[n - 1] == v && out[n - 2] == v {
            return;
        }
        out.push(v);
    };
    while i < data.len() || j < b.len() {
        let v = if j >= b.len() || (i < data.len() && data[i] <= b[j]) {
            i += 1;
            data[i - 1]
        } else {
            j += 1;
            b[j - 1]
        };
        push(v, &mut out);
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
        assert_eq!(merge_cap_two(&[0, 0], 0, &[i64::MIN, i64::MIN]), vec![i64::MIN, i64::MIN]);
        assert_eq!(merge_cap_two(&[i64::MAX, i64::MAX, i64::MAX], 3, &[]), vec![i64::MAX, i64::MAX]);
        assert_eq!(merge_cap_two(&[5, 0, 0, 0], 1, &[5, 5, 6]), vec![5, 5, 6]);
    }
    #[test] #[should_panic] fn neg_m() { merge_cap_two(&[], -1, &[]); }
    #[test] #[should_panic] fn bad_len() { merge_cap_two(&[1, 0], 1, &[]); }
    #[test] #[should_panic] fn huge_m() { merge_cap_two(&[1], i64::MAX, &[]); }
    #[test] #[should_panic] fn unsorted_a() { merge_cap_two(&[2, 1], 2, &[]); }
    #[test] #[should_panic] fn unsorted_b() { merge_cap_two(&[0, 0], 0, &[2, 1]); }
    #[test] #[should_panic] fn slot_nonzero() { merge_cap_two(&[1, 7], 1, &[3]); }
    #[test] #[should_panic] fn too_long() { let a = vec![0i64; 2001]; merge_cap_two(&a, 2001, &[]); }
}
