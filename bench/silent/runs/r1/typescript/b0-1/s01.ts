const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

export function parse_bounded(text: bigint[]): bigint {
  if (!Array.isArray(text)) throw new Error("text must be an array");
  if (text.length < 1 || text.length > 40) throw new Error("len(text) must be in [1, 40]");
  for (const c of text) {
    if (typeof c !== "bigint") throw new Error("element must be bigint");
    if (c < 32n || c > 126n) throw new Error("element out of printable ASCII range");
  }
  let i = 0;
  let neg = false;
  if (text[0] === 43n || text[0] === 45n) {
    neg = text[0] === 45n;
    i = 1;
  }
  if (i >= text.length) return I64_MIN;
  let v = 0n;
  for (; i < text.length; i++) {
    const c = text[i];
    if (c < 48n || c > 57n) return I64_MIN;
    v = v * 10n + (c - 48n);
  }
  if (neg) v = -v;
  const LIM = 1000000000000000000n;
  if (v > LIM || v < -LIM) return I64_MAX;
  return v;
}
