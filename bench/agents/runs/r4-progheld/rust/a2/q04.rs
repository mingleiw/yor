use std::collections::VecDeque;

struct Proc {
    bursts: Vec<i64>,
    idx: usize,
    rem: i64,
    level: usize,
    ready_at: Option<i64>,
    finished: bool,
    finish: i64,
    wait: i64,
}

pub fn cpu_sched(procs: &[i64]) -> Vec<i64> {
    // Parse
    let mut ps: Vec<Proc> = Vec::new();
    let mut i = 0usize;
    let len = procs.len();
    while i < len {
        let arrival = procs[i];
        if !(0..=100).contains(&arrival) || i + 1 >= len {
            return vec![-1, ps.len() as i64];
        }
        let n = procs[i + 1];
        if !(1..=9).contains(&n) || n % 2 == 0 {
            return vec![-1, ps.len() as i64];
        }
        let n = n as usize;
        if i + 2 + n > len {
            return vec![-1, ps.len() as i64];
        }
        let bursts: Vec<i64> = procs[i + 2..i + 2 + n].to_vec();
        if bursts.iter().any(|&b| !(1..=20).contains(&b)) {
            return vec![-1, ps.len() as i64];
        }
        let rem = bursts[0];
        ps.push(Proc {
            bursts,
            idx: 0,
            rem,
            level: 0,
            ready_at: Some(arrival),
            finished: false,
            finish: 0,
            wait: 0,
        });
        i += 2 + n;
    }

    let quantum = [2i64, 4];
    let mut queues: [VecDeque<usize>; 3] = [VecDeque::new(), VecDeque::new(), VecDeque::new()];
    let mut running: Option<usize> = None;
    let mut qused: i64 = 0;
    let mut dispatches: i64 = 0;
    let mut t: i64 = 0;
    loop {
        if ps.iter().all(|p| p.finished) {
            break;
        }
        // 1
        for (id, p) in ps.iter_mut().enumerate() {
            if p.ready_at == Some(t) {
                p.ready_at = None;
                queues[p.level].push_back(id);
            }
        }
        // 2
        if let Some(r) = running {
            let lvl = ps[r].level;
            if (0..lvl).any(|j| !queues[j].is_empty()) {
                queues[lvl].push_back(r);
                running = None;
            }
        }
        // 3
        if running.is_none() {
            for q in queues.iter_mut() {
                if let Some(id) = q.pop_front() {
                    running = Some(id);
                    qused = 0;
                    dispatches += 1;
                    break;
                }
            }
        }
        // 4
        if let Some(r) = running {
            ps[r].rem -= 1;
            qused += 1;
        }
        for q in queues.iter() {
            for &id in q.iter() {
                ps[id].wait += 1;
            }
        }
        // 5
        if let Some(r) = running {
            let p = &mut ps[r];
            if p.rem == 0 {
                running = None;
                if p.idx + 1 == p.bursts.len() {
                    p.finished = true;
                    p.finish = t + 1;
                } else {
                    let l = p.bursts[p.idx + 1];
                    p.ready_at = Some(t + 1 + l);
                    p.idx += 2;
                    p.rem = p.bursts[p.idx];
                }
            } else if p.level < 2 && qused == quantum[p.level] {
                running = None;
                p.level += 1;
                queues[p.level].push_back(r);
            }
        }
        t += 1;
    }

    let mut out = vec![dispatches];
    for p in &ps {
        out.push(p.finish);
        out.push(p.wait);
        out.push(p.level as i64);
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn basic() {
        assert_eq!(cpu_sched(&[]), vec![0]);
        assert_eq!(cpu_sched(&[0, 1, 5]), vec![2, 5, 0, 1]);
        assert_eq!(cpu_sched(&[0, 1, 3, 0, 1, 1]), vec![3, 4, 1, 1, 3, 2, 0]);
        assert_eq!(cpu_sched(&[0, 1, 10, 3, 1, 1]), vec![5, 11, 1, 2, 4, 0, 0]);
        assert_eq!(cpu_sched(&[0, 3, 1, 2, 1]), vec![2, 4, 0, 0]);
        assert_eq!(cpu_sched(&[0, 2, 1, 1]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, 1, 5, 0, 3, 1]), vec![-1, 1]);
        assert_eq!(cpu_sched(&[101, 1, 1]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, 1, 21]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, -1, 1]), vec![-1, 0]);
        assert_eq!(cpu_sched(&[0, 1, 0]), vec![-1, 0]);
        // big stress: no panic
        let mut v = Vec::new();
        for k in 0..30 { v.extend_from_slice(&[100 - (k % 3), 9, 20, 20, 20, 20, 20, 20, 20, 20, 20]); }
        let r = cpu_sched(&v[..300.min(v.len()) - (300.min(v.len()) % 11)]);
        assert!(r[0] > 0);
    }
}
