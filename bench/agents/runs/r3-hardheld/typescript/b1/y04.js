"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.ipv6 = ipv6;
const INVALID = [-1n];
function parseGroups(part) {
    // part is non-empty; groups separated by single ':'
    const gs = part.split(":");
    const out = [];
    for (const g of gs) {
        if (!/^[0-9a-fA-F]{1,4}$/.test(g))
            return null;
        out.push(BigInt(parseInt(g, 16)));
    }
    return out;
}
function ipv6(s) {
    let str = "";
    for (const c of s) {
        if (c < 0n || c > 127n)
            return INVALID;
        str += String.fromCharCode(Number(c));
    }
    if (!/^[0-9a-fA-F:]*$/.test(str))
        return INVALID;
    if (str.includes(":::"))
        return INVALID;
    const parts = str.split("::");
    if (parts.length > 2)
        return INVALID;
    if (parts.length === 1) {
        if (str.length === 0)
            return INVALID;
        const g = parseGroups(str);
        if (g === null || g.length !== 8)
            return INVALID;
        return g;
    }
    const left = parts[0] === "" ? [] : parseGroups(parts[0]);
    const right = parts[1] === "" ? [] : parseGroups(parts[1]);
    if (left === null || right === null)
        return INVALID;
    if (left.length + right.length > 7)
        return INVALID;
    const zeros = [];
    for (let i = 0; i < 8 - left.length - right.length; i++)
        zeros.push(0n);
    return [...left, ...zeros, ...right];
}
