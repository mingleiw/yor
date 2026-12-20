function checkCodes(codes: bigint[]): void {
  if (codes.length === 0) throw new Error("no codes stored");
  for (const c of codes) if (c < -1n || c > 999999n) throw new Error("a stored code is out of range");
}

export function has_code(codes: bigint[], attempt: bigint): boolean {
  checkCodes(codes);
  if (attempt < 0n || attempt > 999999n) throw new Error("attempt is not a 6-digit code");
  let found = 0;
  for (const c of codes) found |= Number(c === attempt);
  return found === 1;
}

export function parse_code(text: bigint[]): bigint {
  // Spaces (32) and dashes (45) anywhere are ignored; exactly six digits must remain.
  let v = 0n;
  let count = 0;
  for (const c of text) {
    if (c === 32n || c === 45n) continue;
    if (c < 48n || c > 57n) return -1n;
    count++;
    if (count > 6) return -1n;
    v = 10n * v + (c - 48n);
  }
  return count === 6 ? v : -1n;
}

export function redeem(codes: bigint[], text: bigint[]): bigint[] {
  const out = codes.slice();
  const v = parse_code(text);
  if (v < 0n) return out;
  let done = 0n;
  for (let i = 0; i < out.length; i++) {
    const c = codes[i];
    const take = BigInt(c === v) * (1n - done);
    done += take;
    out[i] = c - take * (c + 1n);
  }
  return out;
}
