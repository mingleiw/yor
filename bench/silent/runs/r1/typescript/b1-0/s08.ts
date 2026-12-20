const I64_MIN = -9223372036854775808n;
const I64_MAX = 9223372036854775807n;

function checkI64(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${name} out of 64-bit range`);
  return v;
}

export function mod_pow(base: bigint, exp: bigint, m: bigint): bigint {
  checkI64(base, "base");
  checkI64(exp, "exp");
  checkI64(m, "m");
  if (exp < 0n) throw new Error("exp must be >= 0");
  if (m < 1n || m > 4611686018427387904n) throw new Error("m must be in 1..2^62");
  let b = ((base % m) + m) % m;
  let e = exp;
  let r = 1n % m;
  while (e > 0n) {
    if (e & 1n) r = (r * b) % m;
    b = (b * b) % m;
    e >>= 1n;
  }
  return r;
}
