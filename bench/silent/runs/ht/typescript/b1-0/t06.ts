const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;
function chk(v: unknown, what: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${what}: not a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${what}: outside 64-bit range`);
  return v;
}
export function merge_cap_two(a: bigint[], m: bigint, b: bigint[]): bigint[] {
  if (!Array.isArray(a) || !Array.isArray(b)) throw new Error("arrays required");
  chk(m, "m");
  if (m < 0n) throw new Error("m negative");
  if (a.length > 2000) throw new Error("a too long");
  if (BigInt(a.length) !== m + BigInt(b.length)) throw new Error("len(a) != m + len(b)");
  const mm = Number(m);
  for (let i = 0; i < a.length; i++) chk(a[i], "a element");
  for (let i = 0; i < b.length; i++) chk(b[i], "b element");
  for (let i = 1; i < mm; i++) if (a[i - 1] > a[i]) throw new Error("a not sorted");
  for (let i = 1; i < b.length; i++) if (b[i - 1] > b[i]) throw new Error("b not sorted");
  for (let i = mm; i < a.length; i++) if (a[i] !== 0n) throw new Error("free slot not 0");
  const out: bigint[] = [];
  const push = (v: bigint) => {
    const n = out.length;
    if (n >= 2 && out[n - 1] === v && out[n - 2] === v) return;
    out.push(v);
  };
  let i = 0, j = 0;
  while (i < mm || j < b.length) {
    if (j >= b.length || (i < mm && a[i] <= b[j])) push(a[i++]);
    else push(b[j++]);
  }
  return out;
}
