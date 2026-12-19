function isDigit(c: number): boolean {
  return c >= 48 && c <= 57;
}
function isIdentChar(c: number): boolean {
  return isDigit(c) || (c >= 65 && c <= 90) || (c >= 97 && c <= 122) || c === 45;
}

function splitDots(s: string): string[] {
  return s.split(".");
}

function validNumeric(s: string): boolean {
  if (s.length === 0) return false;
  for (let i = 0; i < s.length; i++) if (!isDigit(s.charCodeAt(i))) return false;
  if (s.length > 1 && s.charCodeAt(0) === 48) return false;
  return true;
}

function allDigits(s: string): boolean {
  for (let i = 0; i < s.length; i++) if (!isDigit(s.charCodeAt(i))) return false;
  return true;
}

function validIdent(s: string): boolean {
  if (s.length === 0) return false;
  for (let i = 0; i < s.length; i++) if (!isIdentChar(s.charCodeAt(i))) return false;
  return true;
}

interface Version {
  core: string[];
  pre: string[] | null;
}

function parse(codes: bigint[]): Version | null {
  let s = "";
  for (const c of codes) {
    if (c < 0n || c > 127n) return null;
    s += String.fromCharCode(Number(c));
  }
  let main = s;
  const plus = s.indexOf("+");
  if (plus >= 0) {
    main = s.slice(0, plus);
    const build = s.slice(plus + 1);
    const ids = splitDots(build);
    for (const id of ids) if (!validIdent(id)) return null;
  }
  let coreStr = main;
  let pre: string[] | null = null;
  const dash = main.indexOf("-");
  if (dash >= 0) {
    coreStr = main.slice(0, dash);
    const preStr = main.slice(dash + 1);
    pre = splitDots(preStr);
    for (const id of pre) {
      if (!validIdent(id)) return null;
      if (allDigits(id) && !validNumeric(id)) return null;
    }
  }
  const core = splitDots(coreStr);
  if (core.length !== 3) return null;
  for (const p of core) if (!validNumeric(p)) return null;
  return { core, pre };
}

function cmpNum(a: string, b: string): number {
  // both canonical digit strings without leading zeros
  if (a.length !== b.length) return a.length < b.length ? -1 : 1;
  if (a === b) return 0;
  return a < b ? -1 : 1;
}

function cmpAscii(a: string, b: string): number {
  if (a === b) return 0;
  return a < b ? -1 : 1; // JS string comparison is by UTF-16 code unit = ASCII here
}

export function semver_compare(a: bigint[], b: bigint[]): bigint {
  const va = parse(a);
  const vb = parse(b);
  if (va === null || vb === null) return 2n;
  for (let i = 0; i < 3; i++) {
    const c = cmpNum(va.core[i], vb.core[i]);
    if (c !== 0) return BigInt(c);
  }
  if (va.pre === null && vb.pre === null) return 0n;
  if (va.pre === null) return 1n;
  if (vb.pre === null) return -1n;
  const pa = va.pre;
  const pb = vb.pre;
  const n = Math.min(pa.length, pb.length);
  for (let i = 0; i < n; i++) {
    const x = pa[i];
    const y = pb[i];
    const xn = allDigits(x);
    const yn = allDigits(y);
    let c: number;
    if (xn && yn) c = cmpNum(x, y);
    else if (xn) c = -1;
    else if (yn) c = 1;
    else c = cmpAscii(x, y);
    if (c !== 0) return BigInt(c);
  }
  if (pa.length === pb.length) return 0n;
  return pa.length < pb.length ? -1n : 1n;
}
