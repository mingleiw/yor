const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;

function reqI64(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${name} out of signed 64-bit range`);
  return v;
}

export function round_scaled_ratio(num: bigint, den: bigint, scale: bigint): bigint {
  reqI64(num, "num");
  reqI64(den, "den");
  reqI64(scale, "scale");
  if (den === 0n) throw new Error("den must be nonzero");
  if (scale < 1n) throw new Error("scale must be >= 1");
  const n = num * scale;
  const neg = (n < 0n) !== (den < 0n) && n !== 0n;
  const a = n < 0n ? -n : n;
  const b = den < 0n ? -den : den;
  let q = a / b;
  const r = a % b;
  const twice = 2n * r;
  if (twice > b || (twice === b && q % 2n === 1n)) q += 1n;
  const result = neg ? -q : q;
  if (result < I64_MIN || result > I64_MAX) throw new Error("result out of signed 64-bit range");
  return result;
}
