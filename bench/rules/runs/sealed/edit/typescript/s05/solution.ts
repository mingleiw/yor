declare const console: { log(...args: unknown[]): void };

export function metric_query(name: bigint[]): bigint[] {
  const out: bigint[] = [123n, 110n, 97n, 109n, 101n, 61n, 34n]; // {name="
  for (const raw of name) {
    // Metric names are case-insensitive: lowercase ASCII A-Z (65..90) only.
    const c = raw >= 65n && raw <= 90n ? raw + 32n : raw;
    if (c === 34n || c === 92n) out.push(92n);
    out.push(c);
  }
  out.push(34n, 125n); // "}
  return out;
}

export function track_view(user_id: bigint, path: bigint[]): bigint {
  let depth = 0n;
  let prevSep = true;
  for (const c of path) {
    if (c === 47n) {
      prevSep = true;
    } else {
      if (prevSep) depth++;
      prevSep = false;
    }
  }
  console.log(`view user=${user_id}`);
  return depth;
}

export function downsample(points: bigint[], max_points: bigint): bigint[] {
  if (max_points < 1n) throw new Error("max_points must be at least 1");
  for (const p of points) {
    if (p < 0n || p > 1000000000000n) throw new Error("a point is outside 0..10^12");
  }
  const n = BigInt(points.length);
  if (n <= max_points) return points.slice();
  const out: bigint[] = [];
  for (let b = 0n; b < max_points; b++) {
    const lo = (b * n) / max_points, hi = ((b + 1n) * n) / max_points;
    let s = 0n;
    for (let k = lo; k < hi; k++) s += points[Number(k)];
    out.push(s / (hi - lo));
  }
  return out;
}
