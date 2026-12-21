import { normalize_path, link_ok, accept_uploads } from "./solution";
declare const process: { stdout: { write(s: string): void }; stderr: { write(s: string): void }; exitCode?: number };

const s = (t: string): bigint[] => Array.from(t).map((ch) => BigInt(ch.charCodeAt(0)));
const str = (a: bigint[]): string => a.map((c) => String.fromCharCode(Number(c))).join("");
let failures = 0;
function check(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) {
    failures++;
    process.stderr.write(`FAIL ${name}: got ${g} want ${w}\n`);
  }
}
function throws(name: string, f: () => unknown): void {
  try {
    f();
    failures++;
    process.stderr.write(`FAIL ${name}: did not throw\n`);
  } catch (e) {
    /* expected */
  }
}

check("np1", str(normalize_path(s("/a//b/./c/../d/"))), "/a/b/d");
check("np2", str(normalize_path(s("/../x/.."))), "/");
check("np3", str(normalize_path(s("a/b"))), "/a/b");
check("np4", str(normalize_path(s("/"))), "/");
check("np5", str(normalize_path(s("..."))), "/...");
check("np6", str(normalize_path(s("a/..b/.c"))), "/a/..b/.c");
throws("np-empty", () => normalize_path([]));
throws("np-space", () => normalize_path(s("/a b")));
throws("np-ctrl", () => normalize_path([47n, 10n]));
throws("np-hi", () => normalize_path([47n, 200n]));
const longPath = s("/a/..".repeat(200000) + "/z");
check("np-long", str(normalize_path(longPath)), "/z");

check("lk1", link_ok(s("k3Y"), s("/s/k3Y/report.pdf")), true);
check("lk2", link_ok(s("k3Y"), s("/s/k3y")), false);
check("lk3", link_ok(s("k3Y"), s("/s/k3Yz")), false);
check("lk4", link_ok(s("k3Y"), s("/s/k3Y")), true);
check("lk5", link_ok(s("k3Y"), s("/s/k3")), false);
check("lk6", link_ok(s("k3Y"), s("/s/")), false);
check("lk7", link_ok(s("k3Y"), []), false);
check("lk8", link_ok(s("k3Y"), s("/t/k3Y")), false);
check("lk9", link_ok(s("k3Y"), [47n, 115n, 47n, 107n + (1n << 64n), 51n, 89n]), false);
check("lk10", link_ok(s("k3Y"), [47n, 115n, 47n, -9223372036854775808n]), false);
check("lk11", link_ok(s("k3Y"), s("/s/k3Y/")), true);
throws("lk-empty", () => link_ok([], s("/s/x")));
throws("lk-bad", () => link_ok(s("k-3"), s("/s/k-3")));
try {
  link_ok(s("secretKEY!"), s("/s/x"));
} catch (e) {
  check("lk-noleak", String((e as Error).message).includes("secret"), false);
}

const sizes = [5n, 0n, 7n, 3n, -2n];
check("au1", accept_uploads(sizes, 9n), [1n, 0n, 0n, 1n, 0n]);
check("au-nomut", sizes, [5n, 0n, 7n, 3n, -2n]);
check("au-neg", accept_uploads([1n, 2n], -1n), [0n, 0n]);
check("au-empty", accept_uploads([], 5n), []);
check("au-big", accept_uploads([9223372036854775807n, 9223372036854775807n, 1n], 9223372036854775807n), [1n, 0n, 0n]);
const many = new Array<bigint>(300000).fill(1n);
check("au-many", accept_uploads(many, 150000n).filter((x) => x === 1n).length, 150000);

if (failures > 0) {
  process.exitCode = 1;
} else {
  process.stdout.write("all tests passed\n");
}
