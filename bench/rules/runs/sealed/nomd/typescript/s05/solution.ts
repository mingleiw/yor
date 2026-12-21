const QUOTE = 34n;
const BACKSLASH = 92n;
const SLASH = 47n;
const MAX_POINT = 1000000000000n;

function codes(s: string): bigint[] {
  const out: bigint[] = [];
  for (let i = 0; i < s.length; i++) out.push(BigInt(s.charCodeAt(i)));
  return out;
}

// es2020 lib has no `console` typing; reach it through globalThis so the file
// compiles with or without @types/node.
function logLine(line: string): void {
  const g = globalThis as unknown as { console?: { log: (s: string) => void } };
  if (g.console) g.console.log(line);
}

export function metric_query(name: bigint[]): bigint[] {
  const out: bigint[] = codes('{name="');
  for (const c of name) {
    if (c === QUOTE || c === BACKSLASH) out.push(BACKSLASH);
    out.push(c);
  }
  for (const c of codes('"}')) out.push(c);
  return out;
}

export function track_view(user_id: bigint, path: bigint[]): bigint {
  // Log only the user id; the path is user-controlled and is not echoed into the log.
  logLine(`view user=${user_id.toString()}`);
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
  if (max_points < 1n) {
    throw new RangeError("downsample: max_points must be >= 1");
  }
  for (const p of points) {
    if (p < 0n || p > MAX_POINT) {
      throw new RangeError("downsample: every point must be in 0..10^12");
    }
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
