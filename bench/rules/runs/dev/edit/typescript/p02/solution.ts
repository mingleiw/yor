// Comparisons against the secret are constant-time: no early exit, no branch on a secret byte.
// Error messages never contain secret bytes or either token (see RULES.md).
export function tokens_equal(secret: bigint[], given: bigint[]): boolean {
  if (secret.length === 0) throw new Error("tokens_equal: secret is empty");
  // Branch-free range check over the secret: x >> 8n is 0n exactly when 0 <= x <= 255.
  let badSecret = 0n;
  for (const x of secret) badSecret |= x >> 8n;
  if (badSecret !== 0n) throw new Error("tokens_equal: secret holds a value outside 0..255");
  for (let i = 0; i < given.length; i++) {
    const x = given[i];
    if (x < 0n || x > 255n) {
      throw new Error(`tokens_equal: given[${i}] = ${x} is outside 0..255 (given length ${given.length})`);
    }
  }
  // Runs over every position of given, whatever the data; time depends only on given.length.
  let diff = BigInt(secret.length ^ given.length);
  for (let i = 0; i < given.length; i++) {
    const a = i < secret.length ? secret[i] : 256n;
    diff |= a ^ given[i];
  }
  return diff === 0n;
}

function hexval(c: bigint): number {
  if (c >= 48n && c <= 57n) return Number(c - 48n);
  if (c >= 97n && c <= 102n) return Number(c - 87n);
  if (c >= 65n && c <= 70n) return Number(c - 55n);
  return -1;
}

// Length of an optional "0x"/"0X" prefix at the start of text (0 or 2).
function prefixLength(text: bigint[]): number {
  return text.length >= 2 && text[0] === 48n && (text[1] === 120n || text[1] === 88n) ? 2 : 0;
}

// The bytes of a well-formed hex string (optional 0x prefix), or null if malformed.
function decodeHex(text: bigint[]): bigint[] | null {
  const start = prefixLength(text);
  if ((text.length - start) % 2 !== 0) return null;
  const out: bigint[] = [];
  for (let i = start; i < text.length; i += 2) {
    const h = hexval(text[i]), l = hexval(text[i + 1]);
    if (h < 0 || l < 0) return null;
    out.push(BigInt(16 * h + l));
  }
  return out;
}

export function parse_hex(text: bigint[]): bigint[] {
  return decodeHex(text) ?? [];
}

export function check_request(secret: bigint[], text: bigint[]): bigint {
  const b = decodeHex(text);
  if (b === null) return -1n;
  return tokens_equal(secret, b) ? 1n : 0n;
}
