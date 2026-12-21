import { normalize_path, link_ok, accept_uploads } from "./solution";

// Minimal declaration so the test compiles without @types/node (no npm installs allowed).
declare const process: { exitCode?: number; stdout: { write(s: string): void } };

const s = (t: string): bigint[] => Array.from(t).map((c) => BigInt(c.charCodeAt(0)));
const str = (a: bigint[]): string => a.map((c) => String.fromCharCode(Number(c))).join("");
let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) {
    failures++;
    process.exitCode = 1;
    throw new Error(`FAIL ${name}: got ${g} want ${w}`);
  }
}
function throws(name: string, f: () => unknown): void {
  let threw = false;
  try { f(); } catch { threw = true; }
  eq(name + " throws", threw, true);
}

eq("np1", str(normalize_path(s("/a//b/./c/../d/"))), "/a/b/d");
eq("np2", str(normalize_path(s("/../x/.."))), "/");
eq("np3", str(normalize_path(s("a/b"))), "/a/b");
eq("np4", str(normalize_path(s("/"))), "/");
eq("np5", str(normalize_path(s("..."))), "/...");
eq("np6", str(normalize_path(s("a/../../b/.c"))), "/b/.c");
throws("np empty", () => normalize_path([]));
throws("np space", () => normalize_path(s("/a b")));
throws("np ctrl", () => normalize_path([47n, 10n]));
throws("np 127", () => normalize_path([47n, 127n]));
const big = s("/a/..".repeat(200000) + "/z");
eq("np long", str(normalize_path(big)), "/z");
const input = s("/a/./b");
const copy = input.slice();
normalize_path(input);
eq("np no mutate", input, copy);

eq("lk1", link_ok(s("k3Y"), s("/s/k3Y/report.pdf")), true);
eq("lk2", link_ok(s("k3Y"), s("/s/k3y")), false);
eq("lk3", link_ok(s("k3Y"), s("/s/k3Yz")), false);
eq("lk4", link_ok(s("k3Y"), s("/s/k3")), false);
eq("lk5", link_ok(s("k3Y"), s("/s/k3Y")), true);
eq("lk6", link_ok(s("k3Y"), s("/t/k3Y")), false);
eq("lk7", link_ok(s("k3Y"), s("/s/")), false);
eq("lk8", link_ok(s("k3Y"), []), false);
eq("lk9", link_ok(s("k"), [47n, 115n, 47n, 107n - (1n << 63n), 47n]), false);
eq("lk10", link_ok(s("k"), s("/s//k")), false);

const sizes = [5n, 0n, 7n, 3n, -2n];
const sc = sizes.slice();
eq("au1", accept_uploads(sizes, 9n), [1n, 0n, 0n, 1n, 0n]);
eq("au no mutate", sizes, sc);
eq("au2", accept_uploads([1n, 1n], -1n), [0n, 0n]);
eq("au3", accept_uploads([], 5n), []);
eq("au4", accept_uploads([9223372036854775807n, 1n], 9223372036854775807n), [1n, 0n]);

if (failures === 0) process.stdout.write("ALL OK\n");
