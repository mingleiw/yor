// Hex parsing for request text. Never fails on any text (any length, any 64-bit values).

function hexval(c: bigint): number {
  if (c >= 48n && c <= 57n) return Number(c - 48n);
  if (c >= 97n && c <= 102n) return Number(c - 87n);
  if (c >= 65n && c <= 70n) return Number(c - 55n);
  return -1;
}

// Drops one leading "0x" or "0X". Exported for normalize in solution.ts; not part of the public API.
export function withoutHexPrefix(text: bigint[]): bigint[] {
  if (text.length >= 2 && text[0] === 48n && (text[1] === 120n || text[1] === 88n)) return text.slice(2);
  return text;
}

// Bytes of a well-formed hex string (optional 0x/0X prefix), or null when the text is malformed.
// Kept separate from parse_hex so that "" and "0x" (well-formed, no bytes) differ from malformed text.
export function hexBytesOrNull(text: bigint[]): bigint[] | null {
  return hexDigitBytesOrNull(withoutHexPrefix(text));
}

// Bytes of bare hex digits (no prefix allowed), or null when malformed.
// Exported for check_request in solution.ts, which strips the prefix itself (via normalize) and must
// not strip a second one: "0x0x0a" stays malformed. Not part of the public API.
export function hexDigitBytesOrNull(digits: bigint[]): bigint[] | null {
  if (digits.length % 2 !== 0) return null;
  const out: bigint[] = [];
  for (let i = 0; i < digits.length; i += 2) {
    const h = hexval(digits[i]), l = hexval(digits[i + 1]);
    if (h < 0 || l < 0) return null;
    out.push(BigInt(16 * h + l));
  }
  return out;
}

export function parse_hex(text: bigint[]): bigint[] {
  return hexBytesOrNull(text) ?? [];
}
