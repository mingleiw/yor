
function hexValue(c: bigint): bigint {
  if (c >= 48n && c <= 57n) return c - 48n; // 0-9
  if (c >= 97n && c <= 102n) return c - 87n; // a-f
  if (c >= 65n && c <= 70n) return c - 55n; // A-F
  return -1n;
}

function isWellFormedHex(text: bigint[]): boolean {
  if (text.length % 2 !== 0) return false;
  for (const c of text) {
    if (hexValue(c) < 0n) return false;
  }
  return true;
}

export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  // Compare without early exit on content, so timing does not reveal
  // the position of the first differing byte.
  let diff = BigInt(secret.length ^ given.length);
  for (let i = 0; i < secret.length; i++) {
    const g = i < given.length ? given[i] : 0n;
    diff |= secret[i] ^ g;
  }
  return diff === 0n;
}

export function parse_hex(text: bigint[]): bigint[] {
  if (!isWellFormedHex(text)) return [];
  const out: bigint[] = [];
  for (let i = 0; i < text.length; i += 2) {
    out.push(hexValue(text[i]) * 16n + hexValue(text[i + 1]));
  }
  return out;
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  if (!isWellFormedHex(text)) return -1n;
  return tokens_equal(secret, parse_hex(text)) ? 1n : 0n;
}
