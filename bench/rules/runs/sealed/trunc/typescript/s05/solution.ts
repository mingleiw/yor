// Compiled with --lib es2020 only (no DOM, no @types/node), so declare the console we use.
declare const console: { log(...args: unknown[]): void };

const QUOTE = 34n;
const BACKSLASH = 92n;
const SLASH = 47n;
const MAX_POINT = 1_000_000_000_000n;

function codes(text: string): bigint[] {
  return Array.from(text, (ch) => BigInt(ch.codePointAt(0) as number));
}

// Builds `{name="..."}`, escaping every `"` and `\` that comes from the user's text.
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

// Logs only the user id (never the raw path text) and returns the number of non-empty path parts.
export function track_view(user_id: bigint, path: bigint[]): bigint {
  console.log(`view user=${user_id.toString()}`);
  let depth = 0n;
  let partLength = 0;
  for (const c of path) {
    if (c === SLASH) {
      if (partLength > 0) depth += 1n;
      partLength = 0;
    } else {
      partLength += 1;
    }
  }
  if (partLength > 0) depth += 1n;
  return depth;
}

// Validates every call (even ones that need no shrinking), then averages each bucket, rounding down.
export function downsample(points: bigint[], max_points: bigint): bigint[] {
  if (max_points < 1n) {
    throw new RangeError(`downsample: max_points must be >= 1, got ${max_points.toString()}`);
  }
  points.forEach((p, i) => {
    if (p < 0n || p > MAX_POINT) {
      throw new RangeError(`downsample: point ${i} is ${p.toString()}, outside 0..10^12`);
    }
  });
  const n = BigInt(points.length);
  if (n <= max_points) {
    return points.slice();
  }
  const m = max_points;
  const result: bigint[] = [];
  for (let b = 0n; b < m; b += 1n) {
    const start = (b * n) / m;
    const end = ((b + 1n) * n) / m;
    let sum = 0n;
    for (let i = start; i < end; i += 1n) {
      sum += points[Number(i)];
    }
    result.push(sum / (end - start));
  }
  return result;
}
