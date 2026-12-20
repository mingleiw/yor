const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;

function reqBig(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  return v;
}

function hexVal(c: bigint): number {
  if (c >= 48n && c <= 57n) return Number(c - 48n);
  if (c >= 97n && c <= 102n) return Number(c - 97n) + 10;
  if (c >= 65n && c <= 70n) return Number(c - 65n) + 10;
  return -1;
}

export function parse_hex_literal(s: bigint[], err: bigint): bigint {
  if (!Array.isArray(s)) throw new Error("s must be an array");
  reqBig(err, "err");
  if (err < -1000n || err > -1n) throw new Error("err out of range -1000..-1");
  if (s.length > 80) throw new Error("s too long");
  for (let i = 0; i < s.length; i++) {
    const c = reqBig(s[i], "s element");
    if (c < 32n || c > 126n) throw new Error("character code out of printable ASCII range");
  }
  let i = 0;
  let neg = false;
  if (i < s.length && (s[i] === 43n || s[i] === 45n)) {
    neg = s[i] === 45n;
    i++;
  }
  if (i + 1 >= s.length) return err;
  if (s[i] !== 48n) return err;
  if (s[i + 1] !== 120n && s[i + 1] !== 88n) return err;
  i += 2;
  if (i >= s.length) return err;
  let value = 0n;
  let prevDigit = false;
  let digits = 0;
  for (; i < s.length; i++) {
    const c = s[i];
    if (c === 95n) {
      if (!prevDigit) return err;
      if (i + 1 >= s.length || hexVal(s[i + 1]) < 0) return err;
      prevDigit = false;
      continue;
    }
    const v = hexVal(c);
    if (v < 0) return err;
    value = value * 16n + BigInt(v);
    prevDigit = true;
    digits++;
  }
  if (digits === 0) return err;
  if (neg) value = -value;
  if (value < I64_MIN || value > I64_MAX) return err;
  return value;
}
