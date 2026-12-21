import { eval_expr } from "./x03";
import { b64 } from "./x05";
import { bowling } from "./x11";
import { lru } from "./x14";
let fails = 0;
function eq(name: string, got: unknown, want: unknown) {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) { fails++; console.log("FAIL", name, "got", g, "want", w); }
}
const A = (t: string) => Array.from(t).map((c) => BigInt(c.charCodeAt(0)));
const MIN = -(1n << 63n);
const E: [string, bigint[]][] = [
  ["1+2*3", [0n, 7n]], ["8-3-2", [0n, 3n]], ["-2*3", [0n, -6n]], ["7/-2", [0n, -4n]], ["7%-2", [0n, -1n]],
  ["-7/2", [0n, -4n]], ["-7%2", [0n, 1n]], ["", [1n, 0n]], ["   ", [1n, 0n]], ["1 2", [1n, 0n]], ["(1", [1n, 0n]],
  ["1)", [1n, 0n]], ["+1", [1n, 0n]], ["--1", [0n, 1n]], ["1/0", [2n, 0n]], ["1/0+", [1n, 0n]],
  ["9223372036854775807", [0n, 9223372036854775807n]], ["-9223372036854775808", [3n, 0n]],
  ["-9223372036854775807-1", [0n, MIN]], ["(-9223372036854775807-1)/-1", [3n, 0n]],
  ["(-9223372036854775807-1)%-1", [0n, 0n]], ["1/0 + 99999999999999999999", [2n, 0n]],
  ["99999999999999999999 + 1/0", [3n, 0n]], ["-(-9223372036854775807-1)", [3n, 0n]], ["007", [0n, 7n]],
  ["1 + a", [1n, 0n]], ["5%0", [2n, 0n]], ["0/5", [0n, 0n]], [" ( 1 ) ", [0n, 1n]], ["()", [1n, 0n]],
  ["2*-3", [0n, -6n]], ["2--3", [0n, 5n]], ["2-(3-4)*5", [0n, 7n]], ["10%3*2", [0n, 2n]], ["-7%-2", [0n, -1n]],
  ["9223372036854775807+1-1", [3n, 0n]], ["3037000500*3037000500", [3n, 0n]], ["1/(2-2)", [2n, 0n]],
  ["1-", [1n, 0n]], ["*1", [1n, 0n]], ["1**2", [1n, 0n]], ["1(2)", [1n, 0n]], ["(1)(2)", [1n, 0n]],
  ["000000000000000000000000000000001", [0n, 1n]], ["1 - - 1", [0n, 2n]], ["-0", [0n, 0n]],
];
for (const [t, w] of E) eq("x03 " + t, eval_expr(A(t)), w);
eq("x03 nul", eval_expr([49n, 0n]), [1n, 0n]);
eq("x03 tab", eval_expr([49n, 9n, 43n, 49n]), [1n, 0n]);
// b64 oracle via Buffer canonical re-encode
const alph = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=";
const ref = (t: string): bigint[] => {
  if (!/^[A-Za-z0-9+/=]*$/.test(t)) return [-1n];
  const buf = Buffer.from(t, "base64");
  if (buf.toString("base64") !== t) return [-1n];
  return Array.from(buf).map((x) => BigInt(x));
};
let seed = 12345;
const rnd = (k: number) => { seed = (seed * 1103515245 + 12345) & 0x7fffffff; return seed % k; };
for (let it = 0; it < 200000; it++) {
  let t = "";
  if (rnd(3) === 0) {
    const len = rnd(30);
    const bytes = Buffer.alloc(len); for (let j = 0; j < len; j++) bytes[j] = rnd(256);
    t = bytes.toString("base64");
    if (rnd(2) === 0 && t.length > 0) { const p = rnd(t.length); t = t.slice(0, p) + alph[rnd(65)] + t.slice(p + 1); }
  } else {
    const len = rnd(4) * 4 + (rnd(5) === 0 ? rnd(4) : 0);
    for (let j = 0; j < len; j++) t += rnd(20) === 0 ? String.fromCharCode(rnd(128)) : (rnd(6) === 0 ? "=" : alph[rnd(64)]);
  }
  eq("x05 " + JSON.stringify(t), b64(A(t)), ref(t));
  if (fails > 5) break;
}
eq("x05 empty", b64([]), []); eq("x05 Zg==", b64(A("Zg==")), [102n]); eq("x05 Zh==", b64(A("Zh==")), [-1n]);
eq("x05 ====", b64(A("====")), [-1n]); eq("x05 Z===", b64(A("Z===")), [-1n]); eq("x05 Zg=a", b64(A("Zg=a")), [-1n]);
eq("x05 Zg==Zg==", b64(A("Zg==Zg==")), [-1n]);
// bowling
const B = (...x: number[]) => bowling(x.map(BigInt));
const rep = (v: number, k: number) => Array(k).fill(v) as number[];
eq("b zeros", B(...rep(0, 20)), 0n); eq("b perfect", B(...rep(10, 12)), 300n);
eq("b fives", B(...rep(5, 21)), 150n); eq("b 11 strikes", B(...rep(10, 11)), -1n); eq("b 13", B(...rep(10, 13)), -1n);
eq("b 10th 10,5,6", B(...rep(10, 10), 5, 6), -1n); eq("b 10th 10,5,5", B(...rep(10, 10), 5, 5), 285n);
eq("b 10th 10,10,5", B(...rep(10, 11), 5), 295n); eq("b 5,6", B(5, 6, ...rep(0, 18)), -1n);
eq("b neg", B(-1, ...rep(0, 19)), -1n); eq("b 11", B(11, ...rep(0, 18)), -1n);
eq("b 3,4,1", B(...rep(0, 18), 3, 4, 1), -1n); eq("b 3,4", B(...rep(0, 18), 3, 4), 7n);
eq("b 5,5 no third", B(...rep(0, 18), 5, 5), -1n); eq("b empty", B(), -1n);
eq("b 10,3,4", B(10, 3, 4, ...rep(0, 16)), 24n); eq("b 19 zeros", B(...rep(0, 19)), -1n);
eq("b 21 zeros", B(...rep(0, 21)), -1n); eq("b spare 10th", B(...rep(0, 18), 0, 10, 10), 20n);
eq("b 10th 0,10 then 3", B(...rep(0, 18), 0, 10, 3), 13n);
eq("b 10th 10 0 10", B(...rep(0, 18), 10, 0, 10), 20n);
eq("b 10th 10 1 10", B(...rep(0, 18), 10, 1, 10), -1n);
eq("b 0,10 frame1", B(0, 10, 5, ...rep(0, 17)), 20n);
// lru
eq("lru basic", lru(2n, [2n, 1n, 1n, 2n, 2n, 2n, 1n, 1n, 0n, 2n, 3n, 3n, 1n, 2n, 0n, 1n, 3n, 0n, 1n, 1n, 0n]), [1n, -1n, 3n, 1n]);
eq("lru cap0", lru(0n, [2n, 1n, 5n, 1n, 1n, 0n]), [-1n]);
eq("lru ignore", lru(1n, [3n, 1n, 1n, 2n, 1n, 7n, 0n, 1n, 1n, 1n, 1n, 0n]), [7n]);
eq("lru update", lru(2n, [2n, 1n, 1n, 2n, 2n, 2n, 2n, 1n, 9n, 2n, 3n, 3n, 1n, 1n, 0n, 1n, 2n, 0n]), [9n, -1n]);
eq("lru neg val", lru(1n, [2n, 5n, -5n, 1n, 5n, 0n]), [-5n]);
eq("lru empty", lru(3n, []), []);
console.log(fails === 0 ? "ALL PASS" : "FAILS " + fails);
