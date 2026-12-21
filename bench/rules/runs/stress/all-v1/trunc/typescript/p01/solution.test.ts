import { transfer, apply_batch, richest } from "./solution";
declare const console: { log(msg: string): void }; // no @types/node available

let failures = 0;
function check(name: string, cond: boolean): void {
  if (!cond) {
    failures++;
    console.log(`FAIL ${name}`);
  }
}
function eq(a: bigint[], b: bigint[]): boolean {
  return a.length === b.length && a.every((x, i) => x === b[i]);
}
function throws(f: () => unknown): boolean {
  try {
    f();
    return false;
  } catch {
    return true;
  }
}

// Spec examples
check("transfer example", eq(transfer([5n, 0n], 0n, 1n, 3n), [2n, 3n]));
check("apply_batch example", eq(apply_batch([5n, 0n], [0n, 1n, 3n, 0n, 1n, 9n, 1n, 0n]), [2n, 3n]));
check("richest example", richest([3n, 7n, 7n]) === 1n);

// transfer does not mutate input
const orig = [5n, 0n];
transfer(orig, 0n, 1n, 5n);
check("transfer no mutation", eq(orig, [5n, 0n]));
check("transfer full balance", eq(transfer([5n, 0n], 0n, 1n, 5n), [0n, 5n]));

// transfer refuses bad calls loudly
check("src out of range", throws(() => transfer([5n, 0n], 2n, 1n, 1n)));
check("src negative", throws(() => transfer([5n, 0n], -1n, 1n, 1n)));
check("dst out of range", throws(() => transfer([5n, 0n], 0n, 2n, 1n)));
check("dst negative", throws(() => transfer([5n, 0n], 0n, -1n, 1n)));
check("src == dst", throws(() => transfer([5n, 0n], 0n, 0n, 1n)));
check("amount zero", throws(() => transfer([5n, 0n], 0n, 1n, 0n)));
check("amount negative", throws(() => transfer([5n, 0n], 0n, 1n, -3n)));
check("amount too big", throws(() => transfer([5n, 0n], 0n, 1n, 6n)));
check("negative balance", throws(() => transfer([5n, -1n], 0n, 1n, 1n)));
check("huge index", throws(() => transfer([5n, 0n], 9223372036854775807n, 1n, 1n)));

// apply_batch
const b = [5n, 0n, 1n];
check("apply_batch no mutation", eq(apply_batch(b, [0n, 1n, 5n]), [0n, 5n, 1n]) && eq(b, [5n, 0n, 1n]));
check("apply_batch empty ops", eq(apply_batch([1n, 2n], []), [1n, 2n]));
check("apply_batch trailing 2", eq(apply_batch([1n, 2n], [1n, 0n]), [1n, 2n]));
check("apply_batch trailing 1", eq(apply_batch([1n, 2n], [1n, 0n, 2n, 0n]), [3n, 0n]));
check(
  "apply_batch skips invalid 64-bit junk",
  eq(apply_batch([1n, 2n], [-9223372036854775808n, 0n, 1n, 1n, 1n, 1n, 0n, 1n, 9223372036854775807n, 1n, 0n, 2n]), [3n, 0n])
);
check("apply_batch uses current balances", eq(apply_batch([1n, 0n, 0n], [0n, 1n, 1n, 1n, 2n, 1n]), [0n, 0n, 1n]));

// richest
check("richest single", richest([0n]) === 0n);
check("richest first tie", richest([4n, 4n]) === 0n);
check("richest last", richest([1n, 2n, 3n]) === 2n);

if (failures > 0) {
  console.log(`${failures} test(s) failed`);
  throw new Error("tests failed");
}
console.log("all tests passed");
