const TH = ["", "M", "MM", "MMM"];
const HU = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"];
const TE = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"];
const ON = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];

function toRoman(n: number): string {
  return TH[Math.floor(n / 1000)] + HU[Math.floor(n / 100) % 10] + TE[Math.floor(n / 10) % 10] + ON[n % 10];
}

let table: Map<string, number> | null = null;
function getTable(): Map<string, number> {
  if (table === null) {
    table = new Map<string, number>();
    for (let n = 1; n <= 3999; n++) table.set(toRoman(n), n);
  }
  return table;
}

function decode(a: bigint[]): string | null {
  let s = "";
  for (const c of a) {
    if (c < 0n || c > 127n) return null;
    s += String.fromCharCode(Number(c));
  }
  return s;
}

export function roman_add(a: bigint[], b: bigint[]): bigint[] {
  const sa = decode(a);
  const sb = decode(b);
  if (sa === null || sb === null) return [];
  const t = getTable();
  const va = t.get(sa);
  const vb = t.get(sb);
  if (va === undefined || vb === undefined) return [];
  const sum = va + vb;
  if (sum > 3999) return [];
  const r = toRoman(sum);
  const out: bigint[] = [];
  for (let i = 0; i < r.length; i++) out.push(BigInt(r.charCodeAt(i)));
  return out;
}
