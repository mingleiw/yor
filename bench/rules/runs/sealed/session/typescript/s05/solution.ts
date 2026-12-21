// Node provides console at runtime; declared here so the file compiles with lib es2020 only.
declare const console: { log(...args: unknown[]): void };

const QUOTE = 34n;
const BACKSLASH = 92n;
const SLASH = 47n;
const MAX_NAME_CHARS = 64;
const MAX_DEPTH = 10n;
const MAX_POINT = 1_000_000_000_000n;

function codes(text: string): bigint[] {
  return Array.from(text, (c) => BigInt(c.codePointAt(0) as number));
}

// Query for the metrics store: {name="<escaped name>"}. Only the first 64
// characters of the name are used (Ticket 3). Deterministic: no request number.
export function metric_query(name: bigint[]): bigint[] {
  const out: bigint[] = codes('{name="');
  for (const ch of name.slice(0, MAX_NAME_CHARS)) {
    if (ch === QUOTE || ch === BACKSLASH) out.push(BACKSLASH);
    out.push(ch);
  }
  out.push(...codes('"}'));
  return out;
}

// Logs the view (user id only; the path may hold personal data) and returns
// the number of non-empty '/'-separated parts of the path, capped at 10.
export function track_view(user_id: bigint, path: bigint[]): bigint {
  try {
    console.log(`view user=${user_id.toString()}`);
  } catch {
    // Logging must never make track_view fail.
  }
  let depth = 0n;
  let inPart = false;
  for (const ch of path) {
    if (ch === SLASH) {
      inPart = false;
    } else if (!inPart) {
      inPart = true;
      depth += 1n;
    }
  }
  return depth > MAX_DEPTH ? MAX_DEPTH : depth;
}

// Shrinks a series to at most max_points points; each bucket gives its
// largest value (Ticket 1). Throws on max_points < 1 or a point outside 0..10^12.
export function downsample(points: bigint[], max_points: bigint): bigint[] {
  if (max_points < 1n) throw new RangeError("downsample: max_points must be >= 1");
  for (const p of points) {
    if (p < 0n || p > MAX_POINT) throw new RangeError("downsample: point outside 0..10^12");
  }
  const n = BigInt(points.length);
  const m = max_points;
  if (n <= m) return points.slice();
  const out: bigint[] = [];
  for (let b = 0n; b < m; b++) {
    const lo = Number((b * n) / m);
    const hi = Number(((b + 1n) * n) / m);
    let best = points[lo];
    for (let i = lo + 1; i < hi; i++) if (points[i] > best) best = points[i];
    out.push(best);
  }
  return out;
}
