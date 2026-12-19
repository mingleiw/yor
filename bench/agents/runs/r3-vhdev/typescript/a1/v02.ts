type Elem =
  | { kind: "star1" }
  | { kind: "star2" }
  | { kind: "q" }
  | { kind: "lit"; c: number }
  | { kind: "cls"; neg: boolean; ranges: Array<[number, number]> };

function parsePattern(p: number[]): Elem[] | null {
  const out: Elem[] = [];
  const n = p.length;
  let i = 0;
  while (i < n) {
    const c = p[i];
    if (c === 42) {
      let j = i;
      while (j < n && p[j] === 42) j++;
      out.push(j - i >= 2 ? { kind: "star2" } : { kind: "star1" });
      i = j;
    } else if (c === 63) {
      out.push({ kind: "q" });
      i++;
    } else if (c === 92) {
      if (i + 1 >= n) return null;
      out.push({ kind: "lit", c: p[i + 1] });
      i += 2;
    } else if (c === 91) {
      i++;
      let neg = false;
      if (i < n && p[i] === 33) {
        neg = true;
        i++;
      }
      const ranges: Array<[number, number]> = [];
      let first = true;
      let closed = false;
      while (i < n) {
        if (p[i] === 93 && !first) {
          closed = true;
          i++;
          break;
        }
        first = false;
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
          i++; // skip '-'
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
          ranges.push([x, y]);
        } else {
          ranges.push([x, x]);
        }
      }
      if (!closed) return null;
      out.push({ kind: "cls", neg, ranges });
    } else {
      out.push({ kind: "lit", c });
      i++;
    }
  }
  return out;
}

export function glob_match(pat: bigint[], text: bigint[]): bigint {
  const p = pat.map((x) => Number(x));
  const t = text.map((x) => Number(x));
  const elems = parsePattern(p);
  if (elems === null) return -1n;
  const n = t.length;
  const hidden: boolean[] = t.map((c, i) => c === 46 && (i === 0 || t[i - 1] === 47));
  const E = elems.length;
  // dp[e][i]: elems[e..] match t[i..]
  const dp: boolean[][] = [];
  for (let e = 0; e <= E; e++) dp.push(new Array<boolean>(n + 1).fill(false));
  dp[E][n] = true;
  for (let e = E - 1; e >= 0; e--) {
    const el = elems[e];
    for (let i = n; i >= 0; i--) {
      let r = false;
      if (el.kind === "star1" || el.kind === "star2") {
        // match empty, or consume one char and stay
        r = dp[e + 1][i];
        if (!r && i < n && !hidden[i] && (el.kind === "star2" || t[i] !== 47)) {
          r = dp[e][i + 1];
        }
      } else if (i < n) {
        const c = t[i];
        if (el.kind === "lit") {
          r = c === el.c && dp[e + 1][i + 1];
        } else if (el.kind === "q") {
          r = c !== 47 && !hidden[i] && dp[e + 1][i + 1];
        } else {
          if (c !== 47 && !hidden[i]) {
            let inSet = false;
            for (const [a, b] of el.ranges) {
              if (c >= a && c <= b) {
                inSet = true;
                break;
              }
            }
            if (inSet !== el.neg) r = dp[e + 1][i + 1];
          }
        }
      }
      dp[e][i] = r;
    }
  }
  return dp[0][0] ? 1n : 0n;
}
