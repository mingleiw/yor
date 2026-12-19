"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.omaha_hilo = omaha_hilo;
// High hand value: larger is better.
function highValue(cards) {
    const ranks = cards.map((c) => Math.floor(c / 4));
    const suits = cards.map((c) => c % 4);
    const flush = suits.every((x) => x === suits[0]);
    const cnt = new Array(13).fill(0);
    for (const r of ranks)
        cnt[r]++;
    // groups sorted by count desc, then rank desc
    const groups = [];
    for (let r = 12; r >= 0; r--)
        if (cnt[r] > 0)
            groups.push([cnt[r], r]);
    groups.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
    let straightHigh = -1;
    if (groups.length === 5) {
        const desc = groups.map((g) => g[1]); // all counts 1, so ranks descending
        if (desc[0] - desc[4] === 4)
            straightHigh = desc[0];
        else if (desc[0] === 12 && desc[1] === 3 && desc[4] === 0)
            straightHigh = 3; // A-2-3-4-5
    }
    let cat;
    let tie;
    if (straightHigh >= 0 && flush) {
        cat = 8;
        tie = [straightHigh];
    }
    else if (groups[0][0] === 4) {
        cat = 7;
        tie = groups.map((g) => g[1]);
    }
    else if (groups[0][0] === 3 && groups.length === 2) {
        cat = 6;
        tie = groups.map((g) => g[1]);
    }
    else if (flush) {
        cat = 5;
        tie = groups.map((g) => g[1]);
    }
    else if (straightHigh >= 0) {
        cat = 4;
        tie = [straightHigh];
    }
    else if (groups[0][0] === 3) {
        cat = 3;
        tie = groups.map((g) => g[1]);
    }
    else if (groups[0][0] === 2 && groups.length === 3) {
        cat = 2;
        tie = groups.map((g) => g[1]);
    }
    else if (groups[0][0] === 2) {
        cat = 1;
        tie = groups.map((g) => g[1]);
    }
    else {
        cat = 0;
        tie = groups.map((g) => g[1]);
    }
    let v = cat;
    for (let k = 0; k < 5; k++)
        v = v * 13 + (k < tie.length ? tie[k] : 0);
    return v;
}
// Low hand value: smaller is better; -1 if it does not qualify.
function lowValue(cards) {
    const vals = cards.map((c) => {
        const r = Math.floor(c / 4);
        return r === 12 ? 1 : r + 2;
    });
    if (vals.some((v) => v > 8))
        return -1;
    if (new Set(vals).size !== 5)
        return -1;
    vals.sort((a, b) => b - a);
    let v = 0;
    for (const x of vals)
        v = v * 9 + x;
    return v;
}
function omaha_hilo(hole, board) {
    const L = hole.length;
    if (L < 8 || L > 24 || L % 4 !== 0)
        return [-2n];
    if (board.length !== 5)
        return [-2n];
    const all = [...hole, ...board];
    const seen = new Set();
    for (const c of all) {
        if (c < 0n || c > 51n)
            return [-2n];
        if (seen.has(c))
            return [-2n];
        seen.add(c);
    }
    const h = hole.map(Number);
    const b = board.map(Number);
    const np = L / 4;
    const highs = [];
    const lows = [];
    for (let p = 0; p < np; p++) {
        const hc = h.slice(4 * p, 4 * p + 4);
        let best = -1;
        let bestLow = -1;
        for (let i = 0; i < 4; i++)
            for (let j = i + 1; j < 4; j++)
                for (let a = 0; a < 5; a++)
                    for (let c = a + 1; c < 5; c++)
                        for (let e = c + 1; e < 5; e++) {
                            const hand = [hc[i], hc[j], b[a], b[c], b[e]];
                            const hv = highValue(hand);
                            if (hv > best)
                                best = hv;
                            const lv = lowValue(hand);
                            if (lv >= 0 && (bestLow < 0 || lv < bestLow))
                                bestLow = lv;
                        }
        highs.push(best);
        lows.push(bestLow);
    }
    const res = [];
    const mh = Math.max(...highs);
    for (let p = 0; p < np; p++)
        if (highs[p] === mh)
            res.push(BigInt(p));
    res.push(-1n);
    const ql = lows.filter((x) => x >= 0);
    if (ql.length > 0) {
        const ml = Math.min(...ql);
        for (let p = 0; p < np; p++)
            if (lows[p] === ml)
                res.push(BigInt(p));
    }
    return res;
}
