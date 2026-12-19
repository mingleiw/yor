export function three_sum_count(a: bigint[], t: bigint): bigint {
  const n = a.length;
  let c = 0n;
  for (let i = 0; i < n; i++)
    for (let j = i + 1; j < n; j++)
      for (let k = j + 1; k < n; k++)
        if (a[i] + a[j] + a[k] === t) c++;
  return c;
}
