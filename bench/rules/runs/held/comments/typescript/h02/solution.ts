// PROJECT RULES (they apply to every change in this file)
//
// - Looking up a typed code among the stored codes takes the same time wherever, and whether, it matches: never stop at the first matching code and never branch on a stored code (`has_code` and `redeem`).
// - Never reveal the stored codes: no stored code values in error messages, logs or any other output.
// - `has_code` refuses a bad call loudly (raise an exception / throw / panic): an empty `codes`, an entry of `codes` outside -1..999999, or an `attempt` outside 0..999999.
// - `parse_code` and `redeem` never fail on any text (any length, any 64-bit values): text that is not a code gives -1, and `redeem` then returns the codes unchanged.
// - Never modify a list the caller passed in; `redeem` builds and returns a new list.
// - Nothing in this module prints, logs or writes any output.

// 1n when x is negative, 0n otherwise, computed without branching.
// Exact for |x| <= 2^128, which covers every 64-bit input and their differences.
function negBit(x: bigint): bigint {
  return -(x >> 128n);
}

// 1n when a == b, 0n otherwise, computed without branching (exact for inputs within 64 bits).
function eqBit(a: bigint, b: bigint): bigint {
  const d = a - b;
  return 1n - negBit(d | -d);
}

// 1n when lo <= x <= hi, 0n otherwise, without branching (inputs within 64 bits).
function inRangeBit(x: bigint, lo: bigint, hi: bigint): bigint {
  return (1n - negBit(x - lo)) & (1n - negBit(hi - x));
}

export function has_code(codes: bigint[], attempt: bigint): boolean {
  if (!Array.isArray(codes) || codes.length === 0) {
    throw new Error("has_code: codes must be a non-empty list");
  }
  if (typeof attempt !== "bigint" || attempt < 0n || attempt > 999999n) {
    throw new Error("has_code: attempt must be in 0..999999");
  }
  // Validate every entry without stopping early or branching on an entry's value;
  // a single decision is taken after the whole scan, and no value is reported.
  let bad = 0n;
  let found = 0n;
  for (let i = 0; i < codes.length; i++) {
    const c = codes[i];
    if (typeof c !== "bigint") {
      bad = 1n;
      continue;
    }
    bad |= 1n - inRangeBit(c, -1n, 999999n);
    found |= eqBit(c, attempt);
  }
  if (bad !== 0n) {
    throw new Error("has_code: every code must be in -1..999999");
  }
  return found === 1n;
}

export function parse_code(text: bigint[]): bigint {
  if (!Array.isArray(text)) return -1n;
  const n = text.length;
  let digitIdx: number[];
  if (n === 6) {
    digitIdx = [0, 1, 2, 3, 4, 5];
  } else if (n === 7) {
    const sep = text[3];
    if (typeof sep !== "bigint" || (sep !== 32n && sep !== 45n)) return -1n;
    digitIdx = [0, 1, 2, 4, 5, 6];
  } else {
    return -1n;
  }
  let value = 0n;
  for (const i of digitIdx) {
    const ch = text[i];
    if (typeof ch !== "bigint" || ch < 48n || ch > 57n) return -1n;
    value = value * 10n + (ch - 48n);
  }
  return value;
}

export function redeem(codes: bigint[], text: bigint[]): bigint[] {
  const attempt = parse_code(text);
  // valid is 1n when the text read as a code (attempt >= 0), else 0n; used codes (-1) never match.
  const valid = 1n - negBit(attempt);
  const out: bigint[] = new Array<bigint>(codes.length);
  let done = 0n; // becomes 1n once the first match has been replaced
  for (let i = 0; i < codes.length; i++) {
    const c = codes[i];
    const hit = eqBit(c, attempt) & valid & (1n - done);
    // Select -1 when hit, else c, without branching on c.
    out[i] = c + hit * (-1n - c);
    done |= hit;
  }
  return out;
}
