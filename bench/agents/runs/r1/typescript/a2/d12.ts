export function longest_run(a: bigint[]): bigint {
  let best = 0;
  let cur = 0;
  for (let i = 0; i < a.length; i++) {
    if (i > 0 && a[i] === a[i - 1]) cur++;
    else cur = 1;
    if (cur > best) best = cur;
  }
  return BigInt(best);
}
