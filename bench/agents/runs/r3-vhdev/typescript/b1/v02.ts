type Elem =
  | { k: "s1" }
  | { k: "s2" }
  | { k: "q" }
  | { k: "lit"; c: number }
  | { k: "cls"; neg: boolean; set: boolean[] };

function parse(p: number[]): Elem[] | null {
  const out: Elem[] = [];
  const n = p.length;
  let i = 0;
  while (i < n) {
    const c = p[i];
    if (c === 42) {
      let j = i;
      while (j < n && p[j] === 42) j++;
      out.push(j - i >= 2 ? { k: "s2" } : { k: "s1" });
      i = j;
    } else if (c === 63) {
      out.push({ k: "q" });
      i++;
    } else if (c === 92) {
      if (i + 1 >= n) return null;
      out.push({ k: "lit", c: p[i + 1] });
      i += 2;
    } else if (c === 91) {
      i++;
      let neg = false;
      if (i < n && p[i] === 33) {
        neg = true;
        i++;
      }
      const set: boolean[] = new Array(128).fill(false);
      let first = true;
      let closed = false;
      while (true) {
        if (i >= n) return null;
        if (p[i] === 93 && !first) {
          i++;
          closed = true;
          break;
        }
        first = false;
        // read element x
        let x: number;
        if (p[i] === 92) {
          if (i + 1 >= n) return null;
          x = p[i + 1];
          i += 2;
        } else {
          x = p[i];
          i++;
        }
        if (i + 1 < n && p[i] === 45 && p[i + 1] !== 93) {
          // range
          i++;
          let y: number;
          if (p[i] === 92) {
            if (i + 1 >= n) return null;
            y = p[i + 1];
            i += 2;
          } else {
            y = p[i];
            i++;
          }
          if (x > y) return null;
          for (let z = x; z <= y; z++) set[z] = true;
        } else {
          set[x] = true;
        }
      }
      if (!closed) return null;
      out.push({ k: "cls", neg, set });
    } else {
      out.push({ k: "lit", c });
      i++;
    }
  }
  return out;
}

export function glob_match(pat: bigint[], text: bigint[]): bigint {
  const p = pat.map((x) => Number(x));
  const t = text.map((x) => Number(x));
  const els = parse(p);
  if (els === null) return -1n;
  const m = els.length;
  const n = t.length;
  const hidden: boolean[] = t.map((c, i) => c === 46 && (i === 0 || t[i - 1] === 47));
  // dp[e][i]: elements e.. match text i..
  const dp: boolean[][] = [];
  for (let e = 0; e <= m; e++) dp.push(new Array(n + 1).fill(false));
  dp[m][n] = true;
  for (let e = m - 1; e >= 0; e--) {
    const el = els[e];
    for (let i = n; i >= 0; i--) {
      let r = false;
      if (el.k === "s1" || el.k === "s2") {
        // match empty, or consume one char then stay
        r = dp[e + 1][i];
        if (!r && i < n && !hidden[i] && (el.k === "s2" || t[i] !== 47)) r = dp[e][i + 1];
      } else if (i < n) {
        const c = t[i];
        let ok = false;
        if (el.k === "q") ok = c !== 47 && !hidden[i];
        else if (el.k === "lit") ok = c === el.c;
        else {
          if (c !== 47 && !hidden[i]) {
            const mem = c < 128 && el.set[c];
            ok = el.neg ? !mem : mem;
          }
        }
        r = ok && dp[e + 1][i + 1];
      }
      dp[e][i] = r;
    }
  }
  return dp[0][0] ? 1n : 0n;
}
