
// Constant-time comparison: no early exit, no branch on any secret byte.
// Bad values are folded into a flag and reported once, after the loop.
export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) {
    throw new Error("tokens_equal: secret must be non-empty");
  }
  let bad = 0n;
  let diff = 0n;
  for (let i = 0; i < secret.length; i++) {
    const s = secret[i];
    // Index-based (public length), not value-based.
    const g = i < given.length ? given[i] : 0n;
    bad |= s & ~255n;
    diff |= s ^ g;
  }
  for (let i = 0; i < given.length; i++) {
    bad |= given[i] & ~255n;
  }
  if (bad !== 0n) {
    throw new Error("tokens_equal: byte value out of range 0..255");
  }
  const sameLength = secret.length === given.length;
  return sameLength && diff === 0n;
}

function hexDigit(code: bigint): number {
  if (code >= 48n && code <= 57n) return Number(code - 48n);
  if (code >= 97n && code <= 102n) return Number(code - 87n);
  if (code >= 65n && code <= 70n) return Number(code - 55n);
  return -1;
}

export function parse_hex(text: bigint[]): bigint[] {
  if (text.length % 2 !== 0) return [];
  const out: bigint[] = [];
  for (let i = 0; i < text.length; i += 2) {
    const hi = hexDigit(text[i]);
    const lo = hexDigit(text[i + 1]);
    if (hi < 0 || lo < 0) return [];
    out.push(BigInt(hi * 16 + lo));
  }
  return out;
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  const wellFormed = text.length % 2 === 0 && text.every((c) => hexDigit(c) >= 0);
  if (!wellFormed) return -1n;
  return tokens_equal(secret, parse_hex(text)) ? 1n : 0n;
}
