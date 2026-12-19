"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.rpn = rpn;
const MIN = -(2n ** 63n);
const MAX = 2n ** 63n - 1n;
function floorDiv(a, b) {
    const q = a / b; // truncates toward zero
    if (a % b !== 0n && (a < 0n) !== (b < 0n))
        return q - 1n;
    return q;
}
function rpn(s) {
    let str = "";
    for (const c of s) {
        if (c < 0n || c > 127n)
            return [1n, 0n];
        str += String.fromCharCode(Number(c));
    }
    const tokens = str.split(" ");
    const stack = [];
    for (const t of tokens) {
        if (t === "+" || t === "-" || t === "*" || t === "/" || t === "%") {
            if (stack.length < 2)
                return [1n, 0n];
            const b = stack.pop();
            const a = stack.pop();
            let r;
            if (t === "+")
                r = a + b;
            else if (t === "-")
                r = a - b;
            else if (t === "*")
                r = a * b;
            else {
                if (b === 0n)
                    return [2n, 0n];
                const q = floorDiv(a, b);
                r = t === "/" ? q : a - b * q;
            }
            if (r < MIN || r > MAX)
                return [3n, 0n];
            stack.push(r);
        }
        else if (/^-?[0-9]+$/.test(t)) {
            const v = BigInt(t);
            if (v < MIN || v > MAX)
                return [3n, 0n];
            stack.push(v);
        }
        else {
            return [1n, 0n];
        }
    }
    if (stack.length !== 1)
        return [1n, 0n];
    return [0n, stack[0]];
}
