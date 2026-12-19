type JV =
  | { t: 0; v: bigint }
  | { t: 1; n: number }
  | { t: 2; b: boolean }
  | { t: 3 }
  | { t: 4; items: JV[] }
  | { t: 5; keys: string[]; vals: JV[] };

class PErr {
  constructor(public p: number) {}
}

function parseDoc(d: number[]): JV {
  let i = 0;
  const L = d.length;
  const ws = (): void => {
    while (i < L && (d[i] === 32 || d[i] === 10)) i++;
  };
  const fail = (): never => {
    throw new PErr(i);
  };
  const expect = (c: number): void => {
    if (i < L && d[i] === c) i++;
    else fail();
  };
  const isDigit = (c: number): boolean => c >= 48 && c <= 57;

  function str(): [string, number] {
    i++; // opening quote
    let s = '';
    let n = 0;
    for (;;) {
      if (i >= L) fail();
      const c = d[i];
      if (c === 34) {
        i++;
        return [s, n];
      }
      if (c === 92) {
        i++;
        if (i >= L) fail();
        const e = d[i];
        if (e === 34) s += '"';
        else if (e === 92) s += '\\';
        else if (e === 110) s += '\n';
        else fail();
        i++;
        n++;
        continue;
      }
      if (c < 32 || c > 126) fail();
      s += String.fromCharCode(c);
      i++;
      n++;
    }
  }

  function num(): JV {
    const st = i;
    if (d[i] === 45) i++;
    if (i >= L) fail();
    if (d[i] === 48) {
      i++;
    } else if (d[i] >= 49 && d[i] <= 57) {
      while (i < L && isDigit(d[i])) i++;
    } else {
      fail();
    }
    const txt = String.fromCharCode(...d.slice(st, i));
    const v = BigInt(txt);
    const lim = 10n ** 15n;
    if (v > lim || v < -lim) throw new PErr(st);
    return { t: 0, v };
  }

  function lit(word: string, val: JV): JV {
    for (let k = 0; k < word.length; k++) expect(word.charCodeAt(k));
    return val;
  }

  function value(): JV {
    if (i >= L) fail();
    const c = d[i];
    if (c === 123) {
      i++;
      ws();
      const keys: string[] = [];
      const vals: JV[] = [];
      if (i < L && d[i] === 125) {
        i++;
        return { t: 5, keys, vals };
      }
      for (;;) {
        if (!(i < L && d[i] === 34)) fail();
        const ks = i;
        const [k] = str();
        if (keys.includes(k)) throw new PErr(ks);
        keys.push(k);
        ws();
        expect(58);
        ws();
        vals.push(value());
        ws();
        if (i < L && d[i] === 44) {
          i++;
          ws();
          continue;
        }
        if (i < L && d[i] === 125) {
          i++;
          return { t: 5, keys, vals };
        }
        fail();
      }
    }
    if (c === 91) {
      i++;
      ws();
      const items: JV[] = [];
      if (i < L && d[i] === 93) {
        i++;
        return { t: 4, items };
      }
      for (;;) {
        items.push(value());
        ws();
        if (i < L && d[i] === 44) {
          i++;
          ws();
          continue;
        }
        if (i < L && d[i] === 93) {
          i++;
          return { t: 4, items };
        }
        fail();
      }
    }
    if (c === 34) {
      const [, n] = str();
      return { t: 1, n };
    }
    if (c === 45 || isDigit(c)) return num();
    if (c === 116) return lit('true', { t: 2, b: true });
    if (c === 102) return lit('false', { t: 2, b: false });
    if (c === 110) return lit('null', { t: 3 });
    return fail();
  }

  ws();
  const v = value();
  ws();
  if (i < L) fail();
  return v;
}

type Step =
  | { k: 'name'; name: string }
  | { k: 'star' }
  | { k: 'desc'; name: string }
  | { k: 'idx'; i: number };

function parsePath(p: number[]): Step[] {
  let i = 0;
  const L = p.length;
  const fail = (): never => {
    throw new PErr(i);
  };
  const isName = (c: number): boolean =>
    (c >= 65 && c <= 90) || (c >= 97 && c <= 122) || (c >= 48 && c <= 57) || c === 95;
  const name = (): string => {
    const st = i;
    while (i < L && isName(p[i])) i++;
    if (i === st) fail();
    return String.fromCharCode(...p.slice(st, i));
  };
  if (!(i < L && p[i] === 36)) fail();
  i++;
  const steps: Step[] = [];
  while (i < L) {
    const c = p[i];
    if (c === 46) {
      i++;
      if (i < L && p[i] === 46) {
        i++;
        steps.push({ k: 'desc', name: name() });
      } else if (i < L && p[i] === 42) {
        i++;
        steps.push({ k: 'star' });
      } else {
        steps.push({ k: 'name', name: name() });
      }
    } else if (c === 91) {
      i++;
      if (i < L && p[i] === 42) {
        i++;
        steps.push({ k: 'star' });
      } else {
        let neg = false;
        if (i < L && p[i] === 45) {
          neg = true;
          i++;
        }
        const st = i;
        while (i < L && p[i] >= 48 && p[i] <= 57 && i - st < 9) i++;
        if (i === st) fail();
        let v = Number(String.fromCharCode(...p.slice(st, i)));
        if (neg) v = -v;
        steps.push({ k: 'idx', i: v });
      }
      if (!(i < L && p[i] === 93)) fail();
      i++;
    } else {
      fail();
    }
  }
  return steps;
}

function walkDesc(v: JV, name: string, out: JV[]): void {
  if (v.t === 5) {
    for (let j = 0; j < v.keys.length; j++) {
      if (v.keys[j] === name) out.push(v.vals[j]);
      walkDesc(v.vals[j], name, out);
    }
  } else if (v.t === 4) {
    for (const it of v.items) walkDesc(it, name, out);
  }
}

export function json_query(doc: bigint[], path: bigint[]): bigint[] {
  let root: JV;
  try {
    root = parseDoc(doc.map((x) => Number(x)));
  } catch (e) {
    if (e instanceof PErr) return [-1n, BigInt(e.p)];
    throw e;
  }
  let steps: Step[];
  try {
    steps = parsePath(path.map((x) => Number(x)));
  } catch (e) {
    if (e instanceof PErr) return [-2n, BigInt(e.p)];
    throw e;
  }
  let cur: JV[] = [root];
  for (const s of steps) {
    const next: JV[] = [];
    for (const v of cur) {
      if (s.k === 'name') {
        if (v.t === 5) {
          const j = v.keys.indexOf(s.name);
          if (j >= 0) next.push(v.vals[j]);
        }
      } else if (s.k === 'star') {
        if (v.t === 5) next.push(...v.vals);
        else if (v.t === 4) next.push(...v.items);
      } else if (s.k === 'idx') {
        if (v.t === 4) {
          const len = v.items.length;
          const j = s.i < 0 ? len + s.i : s.i;
          if (j >= 0 && j < len) next.push(v.items[j]);
        }
      } else {
        walkDesc(v, s.name, next);
      }
    }
    cur = next;
  }
  const out: bigint[] = [BigInt(cur.length)];
  for (const v of cur) {
    switch (v.t) {
      case 0: out.push(0n, v.v); break;
      case 1: out.push(1n, BigInt(v.n)); break;
      case 2: out.push(2n, v.b ? 1n : 0n); break;
      case 3: out.push(3n, 0n); break;
      case 4: out.push(4n, BigInt(v.items.length)); break;
      case 5: out.push(5n, BigInt(v.vals.length)); break;
    }
  }
  return out;
}
