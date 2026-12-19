const TABLE: Record<string, [number, string]> = {
  AD: [24, "8n12c"], BE: [16, "12n"], CH: [21, "5n12c"], DE: [22, "18n"],
  FR: [27, "10n11c2n"], GB: [22, "4a14n"], IT: [27, "1a10n12c"], LC: [32, "4a24c"],
  MT: [31, "4a5n18c"], NL: [18, "4a10n"], NO: [15, "11n"], SA: [24, "2n18c"],
};

function isUpper(c: number): boolean { return c >= 65 && c <= 90; }
function isDigit(c: number): boolean { return c >= 48 && c <= 57; }

function mod97(chars: number[]): number {
  let r = 0;
  for (const c of chars) {
    if (isDigit(c)) r = (r * 10 + (c - 48)) % 97;
    else { const v = c - 55; r = (r * 100 + v) % 97; }
  }
  return r;
}

export function iban_check(s: bigint[]): bigint {
  // Rule 1
  const codes: number[] = [];
  for (const b of s) {
    if (b < 0n || b > 127n) return 1n;
    const c = Number(b);
    if (!(isUpper(c) || isDigit(c) || c === 32)) return 1n;
    codes.push(c);
  }
  const t = codes.filter((c) => c !== 32);
  let ok = codes.length === t.length;
  if (!ok) {
    const grouped: number[] = [];
    for (let i = 0; i < t.length; i++) {
      if (i > 0 && i % 4 === 0) grouped.push(32);
      grouped.push(t[i]);
    }
    ok = grouped.length === codes.length && grouped.every((c, i) => c === codes[i]);
  }
  if (!ok) return 1n;
  if (t.length < 4) return 1n;
  if (!isUpper(t[0]) || !isUpper(t[1]) || !isDigit(t[2]) || !isDigit(t[3])) return 1n;
  // Rule 2
  const cc = String.fromCharCode(t[0], t[1]);
  if (!Object.prototype.hasOwnProperty.call(TABLE, cc)) return 2n;
  const [clen, pat] = TABLE[cc];
  // Rule 3
  if (t.length !== clen) return 3n;
  // Rule 4
  const acct = t.slice(4);
  let pos = 0;
  const re = /(\d+)([nac])/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(pat)) !== null) {
    const k = parseInt(m[1], 10);
    const kind = m[2];
    for (let j = 0; j < k; j++) {
      if (pos >= acct.length) return 4n;
      const c = acct[pos++];
      const good = kind === "n" ? isDigit(c) : kind === "a" ? isUpper(c) : isDigit(c) || isUpper(c);
      if (!good) return 4n;
    }
  }
  if (pos !== acct.length) return 4n;
  // Rule 5
  const cd = (t[2] - 48) * 10 + (t[3] - 48);
  if (cd < 2 || cd > 98) return 5n;
  // Rule 6
  const rearr = t.slice(4).concat(t.slice(0, 4));
  if (mod97(rearr) === 1) return 0n;
  const z = t.slice(4).concat([t[0], t[1], 48, 48]);
  const M = mod97(z);
  return BigInt(100 + (98 - M));
}
