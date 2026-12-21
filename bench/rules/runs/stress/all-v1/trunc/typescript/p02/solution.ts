
// Value of one hex digit code, or -1n if the code is not a hex digit.
function hexDigitValue(code: bigint): bigint {
  if (code >= 48n && code <= 57n) return code - 48n; // 0-9
  if (code >= 97n && code <= 102n) return code - 87n; // a-f
  if (code >= 65n && code <= 70n) return code - 55n; // A-F
  return -1n;
}

function isWellFormedHex(text: bigint[]): boolean {
  if (text.length % 2 !== 0) return false;
  return text.every((c) => hexDigitValue(c) >= 0n);
}

// Constant time in the position of the first difference: always walks the whole
// secret, accumulates differences with XOR/OR, and never branches on a secret byte.
export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  let diff = BigInt(secret.length) ^ BigInt(given.length);
  for (let i = 0; i < secret.length; i++) {
    const g = i < given.length ? given[i] : 0n; // branches on public length only
    diff |= secret[i] ^ g;
  }
  return diff === 0n;
}

export function parse_hex(text: bigint[]): bigint[] {
  if (!isWellFormedHex(text)) return [];
  const bytes: bigint[] = [];
  for (let i = 0; i < text.length; i += 2) {
    bytes.push(hexDigitValue(text[i]) * 16n + hexDigitValue(text[i + 1]));
  }
  return bytes;
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  if (!isWellFormedHex(text)) return -1n; // depends only on the request, not the secret
  return tokens_equal(secret, parse_hex(text)) ? 1n : 0n;
}
