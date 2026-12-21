const QUOTE = 34n;
const BACKSLASH = 92n;
const SLASH = 47n;
const MAX_POINT = 1_000_000_000_000n;

// The module compiles with lib es2020 only (no DOM / node typings), so reach the console via globalThis.
const logger = (globalThis as unknown as { console: { log(line: string): void } }).console;

function codes(text: string): bigint[] {
  return Array.from(text, (ch) => BigInt(ch.charCodeAt(0)));
}

// Returns `{name="<escaped name>"}`; every `"` and `\` from `name` gets a `\` before it.
export function metric_query(name: bigint[]): bigint[] {
  const out: bigint[] = codes('{name="');
  for (const c of name) {
    if (c === QUOTE || c === BACKSLASH) {
      out.push(BACKSLASH);
    }
    out.push(c);
  }
  out.push(...codes('"}'));
  return out;
}

// Logs the view (user id only, never the path) and returns the number of non-empty `/`-separated parts.
export function track_view(user_id: bigint, path: bigint[]): bigint {
  logger.log(`view user=${user_id.toString()}`);
  let depth = 0n;
  let inPart = false;
  for (const c of path) {
    if (c === SLASH) {
      inPart = false;
    } else if (!inPart) {
      inPart = true;
      depth += 1n;
    }
  }
  return depth;
}

// Returns at most `max_points` points; bucket b averages points[b*n/m ..< (b+1)*n/m], rounded down.
export function downsample(points: bigint[], max_points: bigint): bigint[] {
  if (max_points < 1n) {
    throw new Error("downsample: max_points must be >= 1");
  }
  for (const p of points) {
    if (p < 0n || p > MAX_POINT) {
      throw new Error("downsample: point outside 0..10^12");
    }
  }
  const n = BigInt(points.length);
  if (n <= max_points) {
    return points.slice();
  }
  const m = max_points;
  const out: bigint[] = [];
  for (let b = 0n; b < m; b++) {
    const lo = (b * n) / m;
    const hi = ((b + 1n) * n) / m;
    let sum = 0n;
    for (let i = lo; i < hi; i++) {
      sum += points[Number(i)];
    }
    out.push(sum / (hi - lo));
  }
  return out;
}
