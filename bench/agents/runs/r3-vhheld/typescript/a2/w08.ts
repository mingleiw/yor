export function isbn13(s: bigint[]): bigint {
  const str = s.map((c) => String.fromCharCode(Number(c))).join("");
  let label = "";
  let body = str;
  for (const lab of ["ISBN-10 ", "ISBN-13 ", "ISBN "]) {
    if (str.startsWith(lab)) {
      label = lab;
      body = str.slice(lab.length);
      break;
    }
  }
  for (const ch of body) {
    if (!((ch >= "0" && ch <= "9") || ch === "X" || ch === "-" || ch === " ")) return -1n;
  }
  const isSep = (ch: string): boolean => ch === "-" || ch === " ";
  const hasHyphen = body.includes("-");
  const hasSpace = body.includes(" ");
  if (hasHyphen && hasSpace) return -1n;
  if (body.length > 0 && (isSep(body[0]) || isSep(body[body.length - 1]))) return -1n;
  for (let i = 0; i + 1 < body.length; i++) {
    if (isSep(body[i]) && isSep(body[i + 1])) return -1n;
  }
  const groups = body.split(/[- ]/);
  const t = groups.join("");
  if (t.length !== 10 && t.length !== 13) return -1n;
  for (let i = 0; i < t.length; i++) {
    if (t[i] === "X" && !(t.length === 10 && i === 9)) return -1n;
  }
  const hasSep = hasHyphen || hasSpace;
  if (hasSep) {
    if (t.length === 10) {
      if (groups.length !== 4 || groups[3].length !== 1) return -1n;
    } else {
      if (groups.length !== 5 || groups[0].length !== 3 || groups[4].length !== 1) return -1n;
    }
  }
  if (label === "ISBN-10 " && t.length !== 10) return -4n;
  if (label === "ISBN-13 " && t.length !== 13) return -4n;
  if (t.length === 13 && !(t.startsWith("978") || t.startsWith("979"))) return -3n;
  const val = (ch: string): number => (ch === "X" ? 10 : ch.charCodeAt(0) - 48);
  if (t.length === 10) {
    let sum = 0;
    for (let i = 0; i < 10; i++) sum += (10 - i) * val(t[i]);
    if (sum % 11 !== 0) return -2n;
    const d12 = "978" + t.slice(0, 9);
    let s13 = 0;
    for (let i = 0; i < 12; i++) s13 += (i % 2 === 0 ? 1 : 3) * val(d12[i]);
    const check = (10 - (s13 % 10)) % 10;
    return BigInt(d12 + String(check));
  } else {
    let sum = 0;
    for (let i = 0; i < 13; i++) sum += (i % 2 === 0 ? 1 : 3) * val(t[i]);
    if (sum % 10 !== 0) return -2n;
    return BigInt(t);
  }
}
