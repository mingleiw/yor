"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.roman_add = roman_add;
const TH = ["", "M", "MM", "MMM"];
const HU = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"];
const TE = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"];
const ON = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];
function toRoman(n) {
    return TH[Math.floor(n / 1000)] + HU[Math.floor(n / 100) % 10] + TE[Math.floor(n / 10) % 10] + ON[n % 10];
}
let TABLE = null;
function table() {
    if (TABLE === null) {
        const m = new Map();
        for (let n = 1; n <= 3999; n++)
            m.set(toRoman(n), n);
        TABLE = m;
    }
    return TABLE;
}
function decode(a) {
    if (a.length === 0 || a.length > 20)
        return -1;
    let s = "";
    for (const c of a) {
        if (c < 0n || c > 127n)
            return -1;
        s += String.fromCharCode(Number(c));
    }
    const v = table().get(s);
    return v === undefined ? -1 : v;
}
function roman_add(a, b) {
    const x = decode(a);
    const y = decode(b);
    if (x < 0 || y < 0)
        return [];
    const sum = x + y;
    if (sum > 3999)
        return [];
    const r = toRoman(sum);
    const out = [];
    for (let i = 0; i < r.length; i++)
        out.push(BigInt(r.charCodeAt(i)));
    return out;
}
