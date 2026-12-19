"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.tokenize = tokenize;
const KEYWORDS = new Set(["if", "else", "while", "for", "return", "fn", "let"]);
const OPS3 = ["<<=", ">>=", "..."];
const OPS2 = ["==", "!=", "<=", ">=", "&&", "||", "<<", ">>", "+=", "-=", "*=", "/=", "++", "--", "->", "::"];
const OPS1 = "+-*/%=<>!&|^~(){}[];,.:";
function tokenize(s) {
    const c = s.map(Number);
    const n = c.length;
    const at = (i) => (i >= 0 && i < n ? c[i] : -1);
    const isDigit = (x) => x >= 48 && x <= 57;
    const isLetter = (x) => (x >= 65 && x <= 90) || (x >= 97 && x <= 122);
    const isHex = (x) => isDigit(x) || (x >= 65 && x <= 70) || (x >= 97 && x <= 102);
    const isIdent = (x) => isLetter(x) || isDigit(x) || x === 95;
    const str = (i, len) => {
        let r = "";
        for (let k = i; k < i + len && k < n; k++)
            r += String.fromCharCode(c[k]);
        return r;
    };
    // run of digits (per pred) where each further digit may be preceded by one '_'; returns end or -1
    const run = (j, pred) => {
        if (!pred(at(j)))
            return -1;
        let k = j + 1;
        while (true) {
            if (pred(at(k)))
                k++;
            else if (at(k) === 95 && pred(at(k + 1)))
                k += 2;
            else
                break;
        }
        return k;
    };
    const parseD = (j) => run(j, isDigit);
    const parseExp = (j) => {
        if (at(j) !== 101 && at(j) !== 69)
            return -1;
        let k = j + 1;
        if (at(k) === 43 || at(k) === 45)
            k++;
        return parseD(k);
    };
    const out = [];
    const err = (p) => [-1n, BigInt(p)];
    let i = 0;
    while (i < n) {
        const ch = c[i];
        if (ch === 32 || ch === 9 || ch === 10 || ch === 13) {
            i++;
            continue;
        }
        if (ch === 47 && at(i + 1) === 47) {
            let j = i + 2;
            while (j < n && c[j] !== 10)
                j++;
            i = j;
            continue;
        }
        if (ch === 47 && at(i + 1) === 42) {
            let depth = 1;
            let j = i + 2;
            while (j < n && depth > 0) {
                if (c[j] === 47 && at(j + 1) === 42) {
                    depth++;
                    j += 2;
                }
                else if (c[j] === 42 && at(j + 1) === 47) {
                    depth--;
                    j += 2;
                }
                else
                    j++;
            }
            if (depth > 0)
                return err(i);
            i = j;
            continue;
        }
        if (isLetter(ch) || ch === 95) {
            let j = i + 1;
            while (j < n && isIdent(c[j]))
                j++;
            const kind = KEYWORDS.has(str(i, j - i)) ? 2 : 1;
            out.push(BigInt(kind * 1000 + (j - i)));
            i = j;
            continue;
        }
        if (isDigit(ch)) {
            let end = -1;
            let kind = 3;
            let isHexNum = false;
            // hexadecimal
            if (ch === 48 && (at(i + 1) === 120 || at(i + 1) === 88)) {
                const h = run(i + 2, isHex);
                if (h >= 0) {
                    end = h;
                    isHexNum = true;
                }
            }
            const d1 = parseD(i); // always >= i+1
            if (d1 > end) {
                end = d1;
                isHexNum = false;
                kind = 3;
            }
            // float: D '.' D [exp]
            if (at(d1) === 46) {
                const d2 = parseD(d1 + 1);
                if (d2 >= 0) {
                    const e = parseExp(d2);
                    const fe = e >= 0 ? e : d2;
                    if (fe > end) {
                        end = fe;
                        isHexNum = false;
                        kind = 4;
                    }
                }
            }
            // float: D exp
            {
                const e = parseExp(d1);
                if (e > end) {
                    end = e;
                    isHexNum = false;
                    kind = 4;
                }
            }
            if (isIdent(at(end)))
                return err(i);
            if (!isHexNum) {
                let digits = 0;
                for (let k = i; k < d1; k++)
                    if (isDigit(c[k]))
                        digits++;
                if (ch === 48 && digits >= 2)
                    return err(i);
            }
            out.push(BigInt(kind * 1000 + (end - i)));
            i = end;
            continue;
        }
        if (ch === 34) {
            let j = i + 1;
            while (true) {
                if (j >= n)
                    return err(i);
                const x = c[j];
                if (x === 34)
                    break;
                if (x === 10 || x === 13)
                    return err(j);
                if (x === 92) {
                    if (j + 1 >= n)
                        return err(i);
                    const y = c[j + 1];
                    if (y === 110 || y === 116 || y === 114 || y === 48 || y === 92 || y === 34) {
                        j += 2;
                    }
                    else if (y === 120 && isHex(at(j + 2)) && isHex(at(j + 3))) {
                        j += 4;
                    }
                    else
                        return err(j);
                    continue;
                }
                j++;
            }
            out.push(BigInt(5000 + (j + 1 - i)));
            i = j + 1;
            continue;
        }
        const s3 = str(i, 3);
        const s2 = str(i, 2);
        let len = 0;
        if (s3.length === 3 && OPS3.includes(s3))
            len = 3;
        else if (s2.length === 2 && OPS2.includes(s2))
            len = 2;
        else if (OPS1.includes(String.fromCharCode(ch)))
            len = 1;
        if (len === 0)
            return err(i);
        out.push(BigInt(6000 + len));
        i += len;
    }
    return out;
}
