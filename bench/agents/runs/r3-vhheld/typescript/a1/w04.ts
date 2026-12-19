const KEYWORDS = new Set(["if", "else", "while", "for", "return", "fn", "let"]);
const OPS3 = ["<<=", ">>=", "..."];
const OPS2 = ["==", "!=", "<=", ">=", "&&", "||", "<<", ">>", "+=", "-=", "*=", "/=", "++", "--", "->", "::"];
const OPS1 = "+-*/%=<>!&|^~(){}[];,.:";

function isDigit(c: number | undefined): boolean {
  return c !== undefined && c >= 48 && c <= 57;
}
function isLetter(c: number | undefined): boolean {
  return c !== undefined && ((c >= 65 && c <= 90) || (c >= 97 && c <= 122));
}
function isHex(c: number | undefined): boolean {
  return c !== undefined && (isDigit(c) || (c >= 65 && c <= 70) || (c >= 97 && c <= 102));
}
function isIdent(c: number | undefined): boolean {
  return isLetter(c) || isDigit(c) || c === 95;
}

export function tokenize(src: bigint[]): bigint[] {
  const s = src.map(Number);
  const n = s.length;
  const out: bigint[] = [];
  const err = (p: number): bigint[] => [-1n, BigInt(p)];
  const tok = (kind: number, len: number) => out.push(BigInt(kind * 1000 + len));

  // D: returns end index (exclusive) or -1 if no digit at p
  const readD = (p: number): number => {
    if (!isDigit(s[p])) return -1;
    p++;
    for (;;) {
      if (isDigit(s[p])) p++;
      else if (s[p] === 95 && isDigit(s[p + 1])) p += 2;
      else break;
    }
    return p;
  };
  const readExp = (p: number): number => {
    if (s[p] !== 101 && s[p] !== 69) return -1;
    let q = p + 1;
    if (s[q] === 43 || s[q] === 45) q++;
    return readD(q);
  };

  let i = 0;
  while (i < n) {
    const c = s[i];
    if (c === 32 || c === 9 || c === 10 || c === 13) {
      i++;
      continue;
    }
    if (c === 47 && s[i + 1] === 47) {
      let j = i + 2;
      while (j < n && s[j] !== 10) j++;
      i = j;
      continue;
    }
    if (c === 47 && s[i + 1] === 42) {
      let depth = 1;
      let j = i + 2;
      while (j < n) {
        if (s[j] === 47 && s[j + 1] === 42) {
          depth++;
          j += 2;
        } else if (s[j] === 42 && s[j + 1] === 47) {
          depth--;
          j += 2;
          if (depth === 0) break;
        } else j++;
      }
      if (depth > 0) return err(i);
      i = j;
      continue;
    }
    if (isLetter(c) || c === 95) {
      let j = i + 1;
      while (j < n && isIdent(s[j])) j++;
      const word = String.fromCharCode(...s.slice(i, j));
      tok(KEYWORDS.has(word) ? 2 : 1, j - i);
      i = j;
      continue;
    }
    if (isDigit(c)) {
      let end: number;
      let kind: number;
      let hex = false;
      if (c === 48 && (s[i + 1] === 120 || s[i + 1] === 88) && isHex(s[i + 2])) {
        let p = i + 3;
        for (;;) {
          if (isHex(s[p])) p++;
          else if (s[p] === 95 && isHex(s[p + 1])) p += 2;
          else break;
        }
        end = p;
        kind = 3;
        hex = true;
      } else {
        const d1 = readD(i);
        let fracEnd = -1;
        if (s[d1] === 46) fracEnd = readD(d1 + 1);
        if (fracEnd >= 0) {
          const e = readExp(fracEnd);
          end = e >= 0 ? e : fracEnd;
          kind = 4;
        } else {
          const e = readExp(d1);
          if (e >= 0) {
            end = e;
            kind = 4;
          } else {
            end = d1;
            kind = 3;
          }
        }
        // leading zero check on first D
        if (c === 48) {
          let digits = 0;
          for (let k = i; k < d1; k++) if (isDigit(s[k])) digits++;
          if (digits >= 2) return err(i);
        }
      }
      if (end < n && isIdent(s[end])) return err(i);
      void hex;
      tok(kind, end - i);
      i = end;
      continue;
    }
    if (c === 34) {
      let j = i + 1;
      for (;;) {
        if (j >= n) return err(i);
        const ch = s[j];
        if (ch === 34) break;
        if (ch === 10 || ch === 13) return err(j);
        if (ch === 92) {
          if (j + 1 >= n) return err(i);
          const e = s[j + 1];
          if (e === 110 || e === 116 || e === 114 || e === 48 || e === 92 || e === 34) {
            j += 2;
          } else if (e === 120 && isHex(s[j + 2]) && isHex(s[j + 3])) {
            j += 4;
          } else {
            return err(j);
          }
          continue;
        }
        j++;
      }
      tok(5, j - i + 1);
      i = j + 1;
      continue;
    }
    // operators
    let len = 0;
    const at = (o: string): boolean => {
      for (let k = 0; k < o.length; k++) if (s[i + k] !== o.charCodeAt(k)) return false;
      return true;
    };
    if (OPS3.some(at)) len = 3;
    else if (OPS2.some(at)) len = 2;
    else if (OPS1.indexOf(String.fromCharCode(c)) >= 0) len = 1;
    if (len === 0) return err(i);
    tok(6, len);
    i += len;
  }
  return out;
}
