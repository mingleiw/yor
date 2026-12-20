pub fn insert_interval(iv: &[i64], ns: i64, ne: i64) -> Vec<i64> {
    let mut out: Vec<i64> = Vec::with_capacity(iv.len() + 2);
    let mut ms = ns as i128;
    let mut me = ne as i128;
    let mut placed = false;
    let mut i = 0;
    while i + 1 < iv.len() {
        let s = iv[i] as i128;
        let e = iv[i + 1] as i128;
        if e + 1 < ms {
            out.push(iv[i]);
            out.push(iv[i + 1]);
        } else if s > me + 1 {
            if !placed {
                out.push(ms as i64);
                out.push(me as i64);
                placed = true;
            }
            out.push(iv[i]);
            out.push(iv[i + 1]);
        } else {
            if s < ms {
                ms = s;
            }
            if e > me {
                me = e;
            }
        }
        i += 2;
    }
    if !placed {
        out.push(ms as i64);
        out.push(me as i64);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    fn brute(iv: &[i64], ns: i64, ne: i64) -> Vec<i64> {
        let mut pts = std::collections::BTreeSet::new();
        for c in iv.chunks(2) {
            for x in c[0]..=c[1] {
                pts.insert(x);
            }
        }
        for x in ns..=ne {
            pts.insert(x);
        }
        let mut out = vec![];
        let mut cur: Option<(i64, i64)> = None;
        for &x in &pts {
            match cur {
                Some((s, e)) if x == e + 1 => cur = Some((s, x)),
                Some((s, e)) => {
                    out.push(s);
                    out.push(e);
                    cur = Some((x, x));
                }
                None => cur = Some((x, x)),
            }
        }
        if let Some((s, e)) = cur {
            out.push(s);
            out.push(e);
        }
        out
    }
    #[test]
    fn examples() {
        assert_eq!(insert_interval(&[], 3, 5), vec![3, 5]);
        assert_eq!(insert_interval(&[1, 3], 4, 6), vec![1, 6]);
        assert_eq!(insert_interval(&[1, 3], 5, 6), vec![1, 3, 5, 6]);
        let mn = i64::MIN;
        let mx = i64::MAX;
        assert_eq!(insert_interval(&[mn, mn, 5, mx], 0, 0), vec![mn, mn, 0, 0, 5, mx]);
        assert_eq!(insert_interval(&[mn, mn, 5, mx], mn + 1, 4), vec![mn, mx]);
        assert_eq!(insert_interval(&[mn, -5, 5, mx], mn, mx), vec![mn, mx]);
        assert_eq!(insert_interval(&[mn, -5], mx, mx), vec![mn, -5, mx, mx]);
        assert_eq!(insert_interval(&[mx, mx], mn, mn), vec![mn, mn, mx, mx]);
    }
    #[test]
    fn random() {
        let mut seed: u64 = 12345;
        let mut rnd = |m: u64| {
            seed ^= seed << 13;
            seed ^= seed >> 7;
            seed ^= seed << 17;
            seed % m
        };
        for _ in 0..20000 {
            let mut iv = vec![];
            let mut x = rnd(5) as i64 - 20;
            let cnt = rnd(6);
            for _ in 0..cnt {
                let s = x + rnd(4) as i64;
                let e = s + rnd(4) as i64;
                iv.push(s);
                iv.push(e);
                x = e + 2;
            }
            let ns = rnd(40) as i64 - 22;
            let ne = ns + rnd(10) as i64;
            assert_eq!(insert_interval(&iv, ns, ne), brute(&iv, ns, ne), "{:?} {} {}", iv, ns, ne);
        }
    }
}
