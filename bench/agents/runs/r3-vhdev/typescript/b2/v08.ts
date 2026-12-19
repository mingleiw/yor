const TABLE: { [cc: string]: [number, string] } = {
  AD: [24, "8n12c"],
  BE: [16, "12n"],
  CH: [21, "5n12c"],
  DE: [22, "18n"],
  FR: [27, "10n11c2n"],
  GB: [22, "4a14n"],
  IT: [27, "1a10n12c"],
  LC: [32, "4a24c"],
  MT: [31, "4a5n18c"],
  NL: [18, "4a10n"],
  NO: [15, "11n"],
  SA: [24, "2n18c"],
};

const isUp = (c: string): boolean => c >= "A" && c <= "Z";
const isDig = (c: string): boolean => c >= "0" && c <= "9";

function mod97(str: string): number {
  let r = 0;
  for (const c of str) {
    if (isDig(c)) {
      r = (r * 10 + (c.charCodeAt(0) - 48)) % 97;
    } else {
      const v = c.charCodeAt(0) - 55; // A=10
      r = (r * 100 + v) % 97;
    }
  }
  return r;
}

export function iban_check(s: bigint[]): bigint {
  // Rule 1
  let str = "";
  for (const b of s) {
    if (b < 0n || b > 127n) return 1n;
    const c = String.fromCharCode(Number(b));
    if (!(isUp(c) || isDig(c) || c === " ")) return 1n;
    str += c;
  }
  const t = str.split(" ").join("");
  const groups: string[] = [];
  for (let i = 0; i < t.length; i += 4) groups.push(t.slice(i, i + 4));
  const grouped = groups.join(" ");
  if (!(str === t || str === grouped)) return 1n;
  if (t.length < 4) return 1n;
  if (!isUp(t[0]) || !isUp(t[1]) || !isDig(t[2]) || !isDig(t[3])) return 1n;
  // Rule 2
  const cc = t.slice(0, 2);
  if (!Object.prototype.hasOwnProperty.call(TABLE, cc)) return 2n;
  const [len, pat] = TABLE[cc];
  // Rule 3
  if (t.length !== len) return 3n;
  // Rule 4
  const acct = t.slice(4);
  let pos = 0;
  const re = /(\d+)([nac])/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(pat)) !== null) {
    const k = parseInt(m[1], 10);
    const kind = m[2];
    for (let j = 0; j < k; j++) {
      const c = acct[pos + j];
      if (c === undefined) return 4n;
      const ok = kind === "n" ? isDig(c) : kind === "a" ? isUp(c) : isUp(c) || isDig(c);
      if (!ok) return 4n;
    }
    pos += k;
  }
  if (pos !== acct.length) return 4n;
  // Rule 5
  const cd = parseInt(t.slice(2, 4), 10);
  if (cd < 2 || cd > 98) return 5n;
  // Rule 6
  const rearr = t.slice(4) + t.slice(0, 4);
  if (mod97(rearr) === 1) return 0n;
  const m0 = mod97(t.slice(4) + t.slice(0, 2) + "00");
  return BigInt(100 + (98 - m0));
}
