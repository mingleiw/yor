declare const console: { log(...args: unknown[]): void };
import { normalize_path, link_ok, accept_uploads } from "./solution";

const enc = (s: string): bigint[] => Array.from(s).map((ch) => BigInt(ch.codePointAt(0)!));
const dec = (a: bigint[]): string => a.map((c) => String.fromCodePoint(Number(c))).join("");
let failures = 0;
function eq(name: string, got: unknown, want: unknown): void {
  const g = JSON.stringify(got, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  const w = JSON.stringify(want, (_k, v) => (typeof v === "bigint" ? v.toString() : v));
  if (g !== w) {
    failures++;
    console.log(`FAIL ${name}: got ${g} want ${w}`);
  }
}
function throws(name: string, f: () => unknown, mustNotContain?: string): void {
  try {
    f();
    failures++;
    console.log(`FAIL ${name}: did not throw`);
  } catch (e) {
    if (mustNotContain && String(e).includes(mustNotContain)) {
      failures++;
      console.log(`FAIL ${name}: message leaks`);
    }
  }
}

// normalize_path
eq("np1", dec(normalize_path(enc("/a//b/./c/../d/"))), "/a/b/d");
eq("np2", dec(normalize_path(enc("/../x/.."))), "/");
eq("np3", dec(normalize_path(enc("a/b"))), "/a/b");
eq("np4", dec(normalize_path(enc("/a/./b?x=/../y"))), "/a/b");
eq("np5", dec(normalize_path(enc("?x"))), "/");
eq("np6", dec(normalize_path(enc("/"))), "/");
eq("np7", dec(normalize_path(enc("..."))), "/...");
eq("np8", dec(normalize_path(enc("/a/b/../../.."))), "/");
throws("np-empty", () => normalize_path([]));
throws("np-space", () => normalize_path(enc("/my docs/x")));
throws("np-accent", () => normalize_path(enc("/résumé.pdf")));
throws("np-space-after-q", () => normalize_path(enc("/a?b c")));
const long = enc("/a".repeat(200000) + "/..".repeat(100000));
eq("np-long", normalize_path(long).length, 200000);

// link_ok
eq("lk1", link_ok(enc("k3Y"), enc("/s/k3Y/report.pdf")), true);
eq("lk2", link_ok(enc("k3Y"), enc("/s/k3y")), true); // case-insensitive after ticket 3
eq("lk3", link_ok(enc("k3Y"), enc("/s/k3Yz")), false);
eq("lk4", link_ok(enc("AbC9"), enc("/s/aBc9/x")), true);
eq("lk5", link_ok(enc("ab"), enc("/S/ab")), false);
eq("lk6", link_ok(enc("ab"), enc("/s/a")), false);
eq("lk7", link_ok(enc("ab"), enc("/s/")), false);
eq("lk8", link_ok(enc("ab"), []), false);
eq("lk9", link_ok(enc("ab"), [47n, 115n, 47n, 97n, 9223372036854775807n]), false);
eq("lk10", link_ok(enc("ab"), [47n, 115n, 47n, -9223372036854775808n, 98n]), false);
eq("lk11", link_ok(enc("a1"), [47n, 115n, 47n, 97n, 17n]), false); // 17|32 = 49 ('1') must not match
eq("lk12", link_ok(enc("a0"), enc("/s/a0/")), true);
eq("lk13", link_ok(enc("Z"), enc("/s/z")), true);
eq("lk14", link_ok(enc("z"), enc("/s/Z")), true);
eq("lk15", link_ok(enc("ab"), enc("/s/a@")), false);
throws("lk-empty", () => link_ok([], enc("/s/x")));
throws("lk-bad", () => link_ok(enc("secretKey-"), enc("/s/x")), "secretKey");
throws("lk-big", () => link_ok([2n ** 70n], enc("/s/x")));

// accept_uploads
eq("au1", accept_uploads([5n, 0n, 7n, 3n, -2n], 9n), [1n, 1n, 0n, 1n, 0n]);
eq("au2", accept_uploads([0n, 1n], -1n), [0n, 0n]);
eq("au3", accept_uploads([], 5n), []);
eq("au4", accept_uploads([9223372036854775807n, 1n], 9223372036854775807n), [1n, 0n]);
eq("au5", accept_uploads([-9223372036854775808n, 0n], 0n), [0n, 1n]);
const input = [3n, 4n];
accept_uploads(input, 5n);
eq("au-nomutate", input, [3n, 4n]);
eq("au-big", accept_uploads(new Array<bigint>(300000).fill(1n), 100000n).filter((x) => x === 1n).length, 100000);

console.log(failures === 0 ? "ALL PASS" : `${failures} FAILURES`);
