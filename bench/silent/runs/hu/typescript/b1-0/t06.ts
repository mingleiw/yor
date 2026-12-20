export function merge_cap_two(a: bigint[], m: bigint, b: bigint[]): bigint[] {
  const mm = Number(m);
  const out: bigint[] = [];
  let i = 0;
  let j = 0;
  const push = (v: bigint): void => {
    const L = out.length;
    if (L >= 2 && out[L - 1] === v && out[L - 2] === v) return;
    out.push(v);
  };
  while (i < mm && j < b.length) {
    if (a[i] <= b[j]) push(a[i++]);
    else push(b[j++]);
  }
  while (i < mm) push(a[i++]);
  while (j < b.length) push(b[j++]);
  return out;
}
