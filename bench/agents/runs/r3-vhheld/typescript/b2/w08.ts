export function isbn13(s: bigint[]): bigint {
  let str = "";
  for (const c of s) str += String.fromCharCode(Number(c));
  let label = 0; // 0 none / "ISBN ", 10, 13
  let body = str;
  if (str.startsWith("ISBN-10 ")) { label = 10; body = str.slice(8); }
  else if (str.startsWith("ISBN-13 ")) { label = 13; body = str.slice(8); }
  else if (str.startsWith("ISBN ")) { label = 0; body = str.slice(5); }
  // format
  let hasHyphen = false, hasSpace = false;
  for (let i = 0; i < body.length; i++) {
    const ch = body[i];
    const isDigit = ch >= "0" && ch <= "9";
    if (isDigit || ch === "X") continue;
    if (ch === "-" || ch === " ") {
      if (ch === "-") hasHyphen = true; else hasSpace = true;
      if (i === 0 || i === body.length - 1) return -1n;
      const prev = body[i - 1];
      if (prev === "-" || prev === " ") return -1n;
      continue;
    }
    return -1n;
  }
  if (hasHyphen && hasSpace) return -1n;
  const groups = body.split(/[- ]/);
  const t = groups.join("");
  const n = t.length;
  if (n !== 10 && n !== 13) return -1n;
  for (let i = 0; i < n; i++) {
    if (t[i] === "X" && !(n === 10 && i === 9)) return -1n;
  }
  if (hasHyphen || hasSpace) {
    if (n === 10) {
      if (groups.length !== 4 || groups[3].length !== 1) return -1n;
    } else {
      if (groups.length !== 5 || groups[0].length !== 3 || groups[4].length !== 1) return -1n;
    }
  }
  if (label !== 0 && label !== n) return -4n;
  if (n === 13 && !(t.startsWith("978") || t.startsWith("979"))) return -3n;
  const val = (ch: string) => (ch === "X" ? 10 : ch.charCodeAt(0) - 48);
  if (n === 10) {
    let sum = 0;
    for (let i = 0; i < 10; i++) sum += (10 - i) * val(t[i]);
    if (sum % 11 !== 0) return -2n;
    const base = "978" + t.slice(0, 9);
    let s13 = 0;
    for (let i = 0; i < 12; i++) s13 += (i % 2 === 0 ? 1 : 3) * val(base[i]);
    const d = (10 - (s13 % 10)) % 10;
    return BigInt(base + String(d));
  } else {
    let sum = 0;
    for (let i = 0; i < 13; i++) sum += (i % 2 === 0 ? 1 : 3) * val(t[i]);
    if (sum % 10 !== 0) return -2n;
    return BigInt(t);
  }
}
