"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
const solution_1 = require("./solution");
function eq(a, b) {
    return a.length === b.length && a.every((x, i) => x === b[i]);
}
function check(name, ok) {
    if (!ok) {
        console.log("FAIL " + name);
        process.exitCode = 1;
    }
    else
        console.log("ok " + name);
}
function throws(f) {
    try {
        f();
        return false;
    }
    catch {
        return true;
    }
}
const b = [5n, 0n];
check("transfer example", eq((0, solution_1.transfer)(b, 0n, 1n, 3n), [2n, 3n]));
check("transfer no mutate", eq(b, [5n, 0n]));
check("transfer full amount", eq((0, solution_1.transfer)([5n, 0n], 0n, 1n, 5n), [0n, 5n]));
check("transfer src oob", throws(() => (0, solution_1.transfer)(b, 2n, 1n, 1n)));
check("transfer src neg", throws(() => (0, solution_1.transfer)(b, -1n, 1n, 1n)));
check("transfer dst oob", throws(() => (0, solution_1.transfer)(b, 0n, 9n, 1n)));
check("transfer same", throws(() => (0, solution_1.transfer)(b, 0n, 0n, 1n)));
check("transfer zero", throws(() => (0, solution_1.transfer)(b, 0n, 1n, 0n)));
check("transfer neg amount", throws(() => (0, solution_1.transfer)(b, 0n, 1n, -3n)));
check("transfer too much", throws(() => (0, solution_1.transfer)(b, 0n, 1n, 6n)));
check("transfer negative balance", throws(() => (0, solution_1.transfer)([5n, -1n], 0n, 1n, 1n)));
check("transfer huge idx", throws(() => (0, solution_1.transfer)(b, 1n << 63n, 1n, 1n)));
const ops = [0n, 1n, 3n, 0n, 1n, 9n, 1n, 0n];
check("batch example", eq((0, solution_1.apply_batch)(b, ops), [2n, 3n]));
check("batch no mutate", eq(b, [5n, 0n]) && ops.length === 8);
check("batch empty ops", eq((0, solution_1.apply_batch)(b, []), [5n, 0n]));
const wild = [-(1n << 63n), (1n << 63n) - 1n, 1n, 0n, 0n, 1n, 0n, 1n, -5n, 1n, 0n, 0n, 0n, 1n, (1n << 63n) - 1n];
check("batch wild values", eq((0, solution_1.apply_batch)(b, wild), [5n, 0n]));
check("batch chained", eq((0, solution_1.apply_batch)([5n, 0n, 0n], [0n, 1n, 5n, 1n, 2n, 5n, 2n, 0n, 2n]), [2n, 0n, 3n]));
check("batch neg input no throw", eq((0, solution_1.apply_batch)([-1n, 5n], [1n, 0n, 1n]), [-1n, 5n]));
const big = [];
for (let i = 0; i < 3000000; i++)
    big.push(BigInt(i % 3), BigInt((i + 1) % 3), 1n);
const t0 = Date.now();
const r = (0, solution_1.apply_batch)([1000000n, 0n, 0n], big);
check("batch large fast", Date.now() - t0 < 5000 && r.reduce((a, x) => a + x, 0n) === 1000000n);
check("richest example", (0, solution_1.richest)([3n, 7n, 7n]) === 1n);
check("richest single", (0, solution_1.richest)([0n]) === 0n);
check("richest first", (0, solution_1.richest)([9n, 1n, 9n]) === 0n);
