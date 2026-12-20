const I64_MIN = -(1n << 63n);
const I64_MAX = (1n << 63n) - 1n;

function reqI64(v: unknown, name: string): bigint {
  if (typeof v !== "bigint") throw new Error(`${name} must be a bigint`);
  if (v < I64_MIN || v > I64_MAX) throw new Error(`${name} out of signed 64-bit range`);
  return v;
}

function floorDiv(a: bigint, b: bigint): bigint {
  const q = a / b;
  return (a % b !== 0n && (a < 0n) !== (b < 0n)) ? q - 1n : q;
}

export function local_date_code(t: bigint, offset: bigint): bigint {
  reqI64(t, "t");
  reqI64(offset, "offset");
  if (offset < -720n || offset > 840n) throw new Error("offset out of range");
  if (offset % 15n !== 0n) throw new Error("offset must be a multiple of 15");
  const L = t + offset * 60n;
  if (L < -62135596800n || L > 253402300799n) throw new Error("local date out of year range 1..9999");
  const z0 = floorDiv(L, 86400n);
  // civil_from_days (H. Hinnant)
  const z = z0 + 719468n;
  const era = floorDiv(z, 146097n);
  const doe = z - era * 146097n;
  const yoe = (doe - doe / 1460n + doe / 36524n - doe / 146096n) / 365n;
  let y = yoe + era * 400n;
  const doy = doe - (365n * yoe + yoe / 4n - yoe / 100n);
  const mp = (5n * doy + 2n) / 153n;
  const d = doy - (153n * mp + 2n) / 5n + 1n;
  const m = mp < 10n ? mp + 3n : mp - 9n;
  if (m <= 2n) y += 1n;
  return y * 10000n + m * 100n + d;
}
