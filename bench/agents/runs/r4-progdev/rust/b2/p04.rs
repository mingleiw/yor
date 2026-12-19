pub fn elevator(floors: i64, cap: i64, reqs: &[i64]) -> Vec<i64> {
    if reqs.len() % 4 != 0 {
        return vec![-1];
    }
    let m = reqs.len() / 4;
    let tm = |i: usize| reqs[4 * i];
    let fr = |i: usize| reqs[4 * i + 1];
    let to = |i: usize| reqs[4 * i + 2];
    let pa = |i: usize| reqs[4 * i + 3];
    let mut valid = vec![false; m];
    let mut pick = vec![-2i64; m];
    let mut drop = vec![-2i64; m];
    let mut remaining = 0usize;
    for i in 0..m {
        valid[i] = (0..=200).contains(&tm(i))
            && (0..floors).contains(&fr(i))
            && (0..floors).contains(&to(i))
            && fr(i) != to(i)
            && pa(i) >= 0;
        if valid[i] {
            remaining += 1;
        }
    }
    let nf = floors.max(1) as usize;
    let capu = cap.max(0) as usize;
    let mut lines: Vec<Vec<usize>> = vec![Vec::new(); nf];
    let mut car: Vec<usize> = Vec::new();
    let mut p: i64 = 0;
    let mut dir: i32 = 0; // 0 idle, 1 up, -1 down
    let mut moves: i64 = 0;
    let mut stops: i64 = 0;
    let wants_up = |i: usize| to(i) > fr(i);
    let mut t: i64 = 0;
    while remaining > 0 && t < 1_000_000 {
        // 1. give up
        for line in lines.iter_mut() {
            let mut keep = Vec::with_capacity(line.len());
            for &i in line.iter() {
                if t > tm(i) + pa(i) {
                    pick[i] = -3;
                    drop[i] = -3;
                    remaining -= 1;
                } else {
                    keep.push(i);
                }
            }
            *line = keep;
        }
        // 2. arrive
        for i in 0..m {
            if valid[i] && tm(i) == t {
                lines[fr(i) as usize].push(i);
            }
        }
        // 3. direction
        let pu = p as usize;
        let room = car.iter().filter(|&&i| to(i) != p).count() < capu;
        let target_up = car.iter().any(|&i| to(i) > p)
            || ((pu + 1)..nf).any(|f| !lines[f].is_empty());
        let target_down = car.iter().any(|&i| to(i) < p) || (0..pu).any(|f| !lines[f].is_empty());
        let here_up = room && lines[pu].iter().any(|&i| wants_up(i));
        let here_down = room && lines[pu].iter().any(|&i| !wants_up(i));
        dir = match dir {
            1 => {
                if target_up || here_up {
                    1
                } else if target_down || here_down {
                    -1
                } else {
                    0
                }
            }
            -1 => {
                if target_down || here_down {
                    -1
                } else if target_up || here_up {
                    1
                } else {
                    0
                }
            }
            _ => {
                if !lines[pu].is_empty() {
                    if wants_up(lines[pu][0]) {
                        1
                    } else {
                        -1
                    }
                } else {
                    let mut nd = 0;
                    for d in 1..nf {
                        if d <= pu && !lines[pu - d].is_empty() {
                            nd = -1;
                            break;
                        }
                        if pu + d < nf && !lines[pu + d].is_empty() {
                            nd = 1;
                            break;
                        }
                    }
                    nd
                }
            }
        };
        // 4. act
        let want_dir = |i: usize| (dir == 1 && wants_up(i)) || (dir == -1 && !wants_up(i));
        let stop = car.iter().any(|&i| to(i) == p) || (room && lines[pu].iter().any(|&i| want_dir(i)));
        if stop {
            stops += 1;
            let mut nc = Vec::with_capacity(car.len());
            for &i in car.iter() {
                if to(i) == p {
                    drop[i] = t;
                    remaining -= 1;
                } else {
                    nc.push(i);
                }
            }
            car = nc;
            let mut nl = Vec::with_capacity(lines[pu].len());
            for &i in lines[pu].iter() {
                if want_dir(i) && car.len() < capu {
                    car.push(i);
                    pick[i] = t;
                } else {
                    nl.push(i);
                }
            }
            lines[pu] = nl;
        } else if dir != 0 {
            let np = p + dir as i64;
            if np >= 0 && np < floors {
                p = np;
                moves += 1;
            }
        }
        t += 1;
    }
    let mut out = vec![moves, stops];
    for i in 0..m {
        out.push(pick[i]);
        out.push(drop[i]);
    }
    out
}
