interface Ver {
  core: bigint[];
  pre: string[] | null;
}

function isDigit(c: string): boolean {
  return c >= "0" && c <= "9";
}
function isIdentChar(c: string): boolean {
  return isDigit(c) || (c >= "A" && c <= "Z") || (c >= "a" && c <= "z") || c === "-";
}
function isNumeric(s: string): boolean {
  if (s.length === 0) return false;
  for (const c of s) if (!isDigit(c)) return false;
  return true;
}
function validNum(s: string): boolean {
  return isNumeric(s) && (s === "0" || s[0] !== "0");
}
function validIdent(s: string): boolean {
  if (s.length === 0) return false;
  for (const c of s) if (!isIdentChar(c)) return false;
  return true;
}

function parse(codes: bigint[]): Ver | null {
  let s = "";
  for (const c of codes) {
    if (c < 0n || c > 127n) return null;
    s += String.fromCharCode(Number(c));
  }
  let main = s;
  let build: string | null = null;
  const plus = s.indexOf("+");
  if (plus >= 0) {
    main = s.slice(0, plus);
    build = s.slice(plus + 1);
  }
  let pre: string | null = null;
  const dash = main.indexOf("-");
  let coreStr = main;
  if (dash >= 0) {
    coreStr = main.slice(0, dash);
    pre = main.slice(dash + 1);
  }
  const parts = coreStr.split(".");
  if (parts.length !== 3) return null;
  for (const p of parts) if (!validNum(p)) return null;
  let preIds: string[] | null = null;
  if (pre !== null) {
    preIds = pre.split(".");
    for (const id of preIds) {
      if (!validIdent(id)) return null;
      if (isNumeric(id) && !validNum(id)) return null;
    }
  }
  if (build !== null) {
    for (const id of build.split(".")) if (!validIdent(id)) return null;
  }
  return { core: parts.map((p) => BigInt(p)), pre: preIds };
}

function cmpBig(a: bigint, b: bigint): bigint {
  return a < b ? -1n : a > b ? 1n : 0n;
}

function cmpStr(a: string, b: string): bigint {
  return a < b ? -1n : a > b ? 1n : 0n;
}

export function semver_compare(a: bigint[], b: bigint[]): bigint {
  const va = parse(a);
  const vb = parse(b);
  if (va === null || vb === null) return 2n;
  for (let i = 0; i < 3; i++) {
    const c = cmpBig(va.core[i], vb.core[i]);
    if (c !== 0n) return c;
  }
  if (va.pre === null && vb.pre === null) return 0n;
  if (va.pre === null) return 1n;
  if (vb.pre === null) return -1n;
  const pa = va.pre, pb = vb.pre;
  const n = Math.min(pa.length, pb.length);
  for (let i = 0; i < n; i++) {
    const x = pa[i], y = pb[i];
    const xn = isNumeric(x), yn = isNumeric(y);
    let c: bigint;
    if (xn && yn) c = cmpBig(BigInt(x), BigInt(y));
    else if (xn) c = -1n;
    else if (yn) c = 1n;
    else c = cmpStr(x, y);
    if (c !== 0n) return c;
  }
  return cmpBig(BigInt(pa.length), BigInt(pb.length));
}
