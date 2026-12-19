pub fn justify(lens: &[i64], width: i64) -> Vec<i64> {
    // Validate first.
    for &v in lens {
        if v == 0 {
            return vec![-1];
        }
        let l = v.abs();
        if l > width {
            return vec![-1];
        }
    }
    let n = lens.len();
    let mut out: Vec<i64> = Vec::new();
    if n == 0 {
        return out;
    }
    let len_of = |i: usize| lens[i].abs();
    let min_gap = |i: usize| if lens[i] < 0 { 2i64 } else { 1i64 };

    let mut i = 0usize;
    let mut line_no: i64 = 0;
    while i < n {
        line_no += 1;
        // Greedy fill: start with word i.
        let start = i;
        let mut used = len_of(i);
        let mut end = i + 1; // exclusive
        while end < n {
            let cand = used + min_gap(end - 1) + len_of(end);
            if cand <= width {
                used = cand;
                end += 1;
            } else {
                break;
            }
        }
        let count = (end - start) as i64;
        let is_last = end == n;
        out.push(count);
        if is_last || count == 1 {
            for k in start..end - 1 {
                out.push(min_gap(k));
            }
            out.push(width - used);
        } else {
            let g = count - 1;
            let e = width - used;
            let base = e / g;
            let rem = e % g;
            for (idx, k) in (start..end - 1).enumerate() {
                let idx = idx as i64;
                let extra_one = if line_no % 2 == 1 {
                    idx < rem
                } else {
                    idx >= g - rem
                };
                out.push(min_gap(k) + base + if extra_one { 1 } else { 0 });
            }
            out.push(0);
        }
        i = end;
    }
    out
}
