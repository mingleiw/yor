function parseGroup(g: string): number | null {
  if (g.length < 1 || g.length > 4) return null;
  let v = 0;
  for (let i = 0; i < g.length; i++) {
    const c = g.charCodeAt(i);
    let d: number;
    if (c >= 48 && c <= 57) d = c - 48;
    else if (c >= 97 && c <= 102) d = c - 87;
    else if (c >= 65 && c <= 70) d = c - 55;
    else return null;
    v = v * 16 + d;
  }
  return v;
}

function parseSide(side: string): number[] | null {
  if (side === "") return [];
  const out: number[] = [];
  for (const g of side.split(":")) {
    const v = parseGroup(g);
    if (v === null) return null;
    out.push(v);
  }
  return out;
}

export function ipv6(s: bigint[]): bigint[] {
  const BAD = [-1n];
  let str = "";
  for (const c of s) {
    if (c < 0n || c > 127n) return BAD;
    str += String.fromCharCode(Number(c));
  }
  if (str.includes(":::")) return BAD;
  const parts = str.split("::");
  if (parts.length > 2) return BAD;
  if (parts.length === 1) {
    const g = parseSide(str);
    if (g === null || g.length !== 8) return BAD;
    return g.map((x) => BigInt(x));
  }
  const left = parseSide(parts[0]);
  const right = parseSide(parts[1]);
  if (left === null || right === null) return BAD;
  if (left.length + right.length > 7) return BAD;
  const zeros = new Array<number>(8 - left.length - right.length).fill(0);
  return [...left, ...zeros, ...right].map((x) => BigInt(x));
}
