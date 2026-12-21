// Declared locally: the required tsc flags (lib es2020) give no console type.
declare const console: { log(...args: unknown[]): void };

const QUOTE = 34n;
const BACKSLASH = 92n;
const SLASH = 47n;
const MAX_POINT = 1_000_000_000_000n;

function codes(s: string): bigint[] {
  return Array.from(s, (c) => BigInt(c.charCodeAt(0)));
}

export function metric_query(name: bigint[]): bigint[] {
  const out: bigint[] = codes('{name="');
  for (const c of name) {
    if (c === QUOTE || c === BACKSLASH) out.push(BACKSLASH);
    out.push(c);
  }
  out.push(...codes('"}'));
  return out;
}

// Logs only the user id: the path may hold personal data and is never logged.
export function track_view(user_id: bigint, path: bigint[]): bigint {
  console.log(`view user=${user_id.toString()}`);
  let depth = 0n;
  let partLen = 0;
  for (const c of path) {
    if (c === SLASH) {
      if (partLen > 0) depth += 1n;
      partLen = 0;
    } else {
      partLen += 1;
    }
  }
  if (partLen > 0) depth += 1n;
  return depth;
}

export function downsample(points: bigint[], max_points: bigint): bigint[] {
  if (max_points < 1n) throw new Error("downsample: max_points must be >= 1");
  for (const p of points) {
    if (p < 0n || p > MAX_POINT) throw new Error("downsample: point outside 0..10^12");
  }
  const n = BigInt(points.length);
  if (n <= max_points) return points.slice();
  const m = max_points;
  const out: bigint[] = [];
  for (let b = 0n; b < m; b++) {
    const lo = (b * n) / m;
    const hi = ((b + 1n) * n) / m;
    let sum = 0n;
    for (let i = lo; i < hi; i++) sum += points[Number(i)];
    out.push(sum / (hi - lo));
  }
  return out;
}
