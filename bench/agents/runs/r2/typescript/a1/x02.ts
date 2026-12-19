const TH = ["", "M", "MM", "MMM"];
const HU = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"];
const TE = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"];
const ON = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"];
let table: Map<string, number> | null = null;
function getTable(): Map<string, number> {
  if (table === null) {
    table = new Map<string, number>();
    for (let v = 1; v <= 3999; v++) {
      const s = TH[Math.floor(v / 1000)] + HU[Math.floor(v / 100) % 10] + TE[Math.floor(v / 10) % 10] + ON[v % 10];
      table.set(s, v);
    }
  }
  return table;
}
export function roman_value(s: bigint[]): bigint {
  let str = "";
  for (const c of s) {
    if (c < 0n || c > 127n) return 0n;
    str += String.fromCharCode(Number(c));
  }
  const v = getTable().get(str);
  return v === undefined ? 0n : BigInt(v);
}
