"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.regex_match = regex_match;
class Invalid extends Error {
}
function regex_match(pat, text) {
    const p = pat.map(Number);
    const s = text.map(Number);
    const L = p.length;
    let pos = 0;
    let nextId = 0;
    const fail = () => {
        throw new Invalid();
    };
    const isDigit = (c) => c >= 48 && c <= 57;
    const isQuant = (c) => c === 42 || c === 43 || c === 63 || c === 123; // * + ? {
    const parseAlt = () => {
        const items = [parseSeq()];
        while (pos < L && p[pos] === 124) {
            pos++;
            items.push(parseSeq());
        }
        return { t: "alt", items, id: nextId++ };
    };
    const parseSeq = () => {
        const items = [];
        while (pos < L && p[pos] !== 124 && p[pos] !== 41) {
            items.push(parsePiece());
        }
        return { t: "seq", items, id: nextId++ };
    };
    const parseNum = () => {
        let k = 0;
        let v = 0;
        while (pos < L && isDigit(p[pos])) {
            v = v * 10 + (p[pos] - 48);
            pos++;
            k++;
        }
        if (k < 1 || k > 2)
            fail();
        return v;
    };
    const parsePiece = () => {
        if (isQuant(p[pos]))
            fail();
        const atom = parseAtom();
        if (pos < L && isQuant(p[pos])) {
            const c = p[pos++];
            let min = 0;
            let max = Infinity;
            if (c === 42) {
                min = 0;
            }
            else if (c === 43) {
                min = 1;
            }
            else if (c === 63) {
                max = 1;
            }
            else {
                min = parseNum();
                if (pos >= L)
                    fail();
                if (p[pos] === 125) {
                    max = min;
                    pos++;
                }
                else if (p[pos] === 44) {
                    pos++;
                    if (pos >= L)
                        fail();
                    if (p[pos] === 125) {
                        pos++;
                    }
                    else {
                        max = parseNum();
                        if (pos >= L || p[pos] !== 125)
                            fail();
                        pos++;
                    }
                }
                else
                    fail();
                if (min > 20)
                    fail();
                if (max !== Infinity && (max > 20 || min > max))
                    fail();
            }
            return { t: "rep", sub: atom, min, max, id: nextId++ };
        }
        return atom;
    };
    const single = (c) => {
        const mem = new Array(128).fill(false);
        mem[c] = true;
        return { t: "set", neg: false, any: false, mem, id: nextId++ };
    };
    const parseAtom = () => {
        const c = p[pos];
        if (c === 40) {
            pos++;
            const a = parseAlt();
            if (pos >= L || p[pos] !== 41)
                fail();
            pos++;
            return a;
        }
        if (c === 46) {
            pos++;
            return { t: "set", neg: false, any: true, mem: [], id: nextId++ };
        }
        if (c === 91)
            return parseClass();
        if (c === 92) {
            if (pos + 1 >= L)
                fail();
            pos += 2;
            return single(p[pos - 1]);
        }
        // ')' and '|' are never reached here; quantifiers are rejected in parsePiece
        pos++;
        return single(c);
    };
    const readElem = () => {
        if (pos >= L)
            fail();
        if (p[pos] === 92) {
            if (pos + 1 >= L)
                fail();
            pos += 2;
            return p[pos - 1];
        }
        return p[pos++];
    };
    const parseClass = () => {
        pos++; // '['
        let neg = false;
        if (pos < L && p[pos] === 94) {
            neg = true;
            pos++;
        }
        const mem = new Array(128).fill(false);
        let first = true;
        while (true) {
            if (pos >= L)
                fail();
            if (p[pos] === 93 && !first) {
                pos++;
                break;
            }
            first = false;
            const x = readElem();
            if (pos + 1 < L && p[pos] === 45 && p[pos + 1] !== 93) {
                pos++; // '-'
                const y = readElem();
                if (x > y)
                    fail();
                for (let k = x; k <= y; k++)
                    mem[k] = true;
            }
            else {
                mem[x] = true;
            }
        }
        return { t: "set", neg, any: false, mem, id: nextId++ };
    };
    let root;
    try {
        root = parseAlt();
        if (pos !== L)
            fail(); // unmatched ')'
    }
    catch (e) {
        if (e instanceof Invalid)
            return -1n;
        throw e;
    }
    const n = s.length;
    const memo = new Map();
    const step = (node, set) => {
        let r = 0;
        for (let i = 0; i <= n; i++)
            if (set & (1 << i))
                r |= match(node, i);
        return r;
    };
    const match = (node, i) => {
        const key = node.id * 32 + i;
        const got = memo.get(key);
        if (got !== undefined)
            return got;
        let r = 0;
        switch (node.t) {
            case "set":
                if (i < n) {
                    const c = s[i];
                    const inSet = node.any ? true : node.mem[c] === true;
                    const ok = node.any ? true : node.neg ? !inSet : inSet;
                    if (ok)
                        r = 1 << (i + 1);
                }
                break;
            case "seq": {
                let cur = 1 << i;
                for (const it of node.items) {
                    cur = step(it, cur);
                    if (cur === 0)
                        break;
                }
                r = cur;
                break;
            }
            case "alt":
                for (const it of node.items)
                    r |= match(it, i);
                break;
            case "rep": {
                let cur = 1 << i;
                for (let k = 0; k < node.min && cur !== 0; k++)
                    cur = step(node.sub, cur);
                let res = cur;
                let frontier = cur;
                const extra = node.max === Infinity ? Infinity : node.max - node.min;
                for (let k = 0; k < extra && frontier !== 0; k++) {
                    const nx = step(node.sub, frontier);
                    const fresh = nx & ~res;
                    res |= nx;
                    frontier = node.max === Infinity ? fresh : nx;
                }
                r = res;
                break;
            }
        }
        memo.set(key, r);
        return r;
    };
    return (match(root, 0) & (1 << n)) !== 0 ? 1n : 0n;
}
