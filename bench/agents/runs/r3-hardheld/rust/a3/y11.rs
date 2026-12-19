pub fn tennis_set(points: &[i64]) -> Vec<i64> {
    let mut ga: i64 = 0;
    let mut gb: i64 = 0;
    let mut pa: i64 = 0;
    let mut pb: i64 = 0;
    for &p in points {
        let tiebreak = ga == 6 && gb == 6;
        if p == 1 {
            pa += 1;
        } else {
            pb += 1;
        }
        let need = if tiebreak { 7 } else { 4 };
        let game_winner = if pa >= need && pa - pb >= 2 {
            1
        } else if pb >= need && pb - pa >= 2 {
            2
        } else {
            0
        };
        if game_winner != 0 {
            if game_winner == 1 {
                ga += 1;
            } else {
                gb += 1;
            }
            pa = 0;
            pb = 0;
            if tiebreak {
                return vec![ga, gb, game_winner];
            }
            if ga >= 6 && ga - gb >= 2 {
                return vec![ga, gb, 1];
            }
            if gb >= 6 && gb - ga >= 2 {
                return vec![ga, gb, 2];
            }
        }
    }
    vec![ga, gb, 0]
}

#[cfg(test)]
mod tests {
    use super::*;
    fn game(w: i64) -> Vec<i64> {
        vec![w; 4]
    }
    #[test]
    fn t() {
        assert_eq!(tennis_set(&[]), vec![0, 0, 0]);
        assert_eq!(tennis_set(&[1, 1, 1]), vec![0, 0, 0]);
        assert_eq!(tennis_set(&[1, 1, 1, 1]), vec![1, 0, 0]);
        // deuce
        assert_eq!(tennis_set(&[1, 2, 1, 2, 1, 2, 1, 2, 1, 1]), vec![1, 0, 0]);
        assert_eq!(tennis_set(&[1, 2, 1, 2, 1, 2, 1, 2, 1]), vec![0, 0, 0]);
        let mut v: Vec<i64> = vec![];
        for _ in 0..6 {
            v.extend(game(1));
        }
        v.extend(game(2));
        assert_eq!(tennis_set(&v), vec![6, 0, 1]);
        // 5-5 -> 7-5
        let mut v: Vec<i64> = vec![];
        for _ in 0..5 {
            v.extend(game(1));
            v.extend(game(2));
        }
        assert_eq!(tennis_set(&v), vec![5, 5, 0]);
        let mut w = v.clone();
        w.extend(game(2));
        assert_eq!(tennis_set(&w), vec![5, 6, 0]);
        w.extend(game(2));
        assert_eq!(tennis_set(&w), vec![5, 7, 2]);
        // 6-6 tiebreak
        let mut t = v.clone();
        t.extend(game(1));
        t.extend(game(2));
        assert_eq!(tennis_set(&t), vec![6, 6, 0]);
        let mut t1 = t.clone();
        t1.extend(vec![1; 6]);
        assert_eq!(tennis_set(&t1), vec![6, 6, 0]);
        t1.push(1);
        assert_eq!(tennis_set(&t1), vec![7, 6, 1]);
        let mut t2 = t.clone();
        for _ in 0..6 {
            t2.push(1);
            t2.push(2);
        }
        t2.push(2);
        assert_eq!(tennis_set(&t2), vec![6, 6, 0]);
        t2.push(2);
        t2.push(1);
        assert_eq!(tennis_set(&t2), vec![6, 7, 2]);
        // 6-4
        let mut v: Vec<i64> = vec![];
        for _ in 0..4 {
            v.extend(game(1));
            v.extend(game(2));
        }
        v.extend(game(1));
        assert_eq!(tennis_set(&v), vec![5, 4, 0]);
        v.extend(game(1));
        assert_eq!(tennis_set(&v), vec![6, 4, 1]);
    }
}
