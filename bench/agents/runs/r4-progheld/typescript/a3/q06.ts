type JV = { k: number; num: bigint; slen: number; items: JV[]; keys: string[] };

class PErr {
  constructor(public p: number) {}
}

const LIMIT = 10n ** 15n;

export function json_query(doc: bigint[], path: bigint[]): bigint[] {
  const d = doc.map((x) => Number(x));
  const n = d.length;
  let i = 0;
  const fail = (p: number): never => { throw new PErr(p); };
  const ws = (): void => { while (i < n && (d[i] === 32 || d[i] === 10)) i++; };
  const cur = (): number => (i < n ? d[i] : -1);
  const isDigit = (c: number): boolean => c >= 48 && c <= 57;
  const mk = (k: number): JV => ({ k, num: 0n, slen: 0, items: [], keys: [] });

  const parseString = (): [string, number] => {
    i++; // opening quote
    let s = "";
    let len = 0;
    for (;;) {
      if (i >= n) fail(n);
      const c = d[i];
      if (c === 34) { i++; break; }
      if (c === 92) {
        i++;
        if (i >= n) fail(n);
        const e = d[i];
        if (e === 34) s += '"';
        else if (e === 92) s += "\\";
        else if (e === 110) s += "\n";
        else fail(i);
        i++;
        len++;
      } else if (c < 32 || c > 126) {
        fail(i);
      } else {
        s += String.fromCharCode(c);
        i++;
        len++;
      }
    }
    return [s, len];
  };

  const parseValue = (): JV => {
    const c = cur();
    if (c === 123) {
      i++;
      const v = mk(5);
      ws();
      if (cur() === 125) { i++; return v; }
      for (;;) {
        if (cur() !== 34) fail(i);
        const ks = i;
        const [key] = parseString();
        if (v.keys.includes(key)) fail(ks);
        ws();
        if (cur() !== 58) fail(i);
        i++;
        ws();
        const child = parseValue();
        v.keys.push(key);
        v.items.push(child);
        ws();
        const t = cur();
        if (t === 44) { i++; ws(); continue; }
        if (t === 125) { i++; return v; }
        fail(i);
      }
    }
    if (c === 91) {
      i++;
      const v = mk(4);
      ws();
      if (cur() === 93) { i++; return v; }
      for (;;) {
        v.items.push(parseValue());
        ws();
        const t = cur();
        if (t === 44) { i++; ws(); continue; }
        if (t === 93) { i++; return v; }
        fail(i);
      }
    }
    if (c === 34) {
      const v = mk(1);
      v.slen = parseString()[1];
      return v;
    }
    if (c === 45 || isDigit(c)) {
      const start = i;
      let neg = false;
      if (c === 45) { neg = true; i++; }
      const ds = i;
      const c2 = cur();
      if (c2 === 48) i++;
      else if (c2 >= 49 && c2 <= 57) { while (i < n && isDigit(d[i])) i++; }
      else fail(i);
      let mag = 0n;
      for (let k = ds; k < i; k++) mag = mag * 10n + BigInt(d[k] - 48);
      if (mag > LIMIT) fail(start);
      const v = mk(0);
      v.num = neg ? -mag : mag;
      return v;
    }
    const lit = (word: string, k: number, val: bigint): JV => {
      for (let q = 0; q < word.length; q++) {
        if (cur() !== word.charCodeAt(q)) fail(i);
        i++;
      }
      const v = mk(k);
      v.num = val;
      return v;
    };
    if (c === 116) return lit("true", 2, 1n);
    if (c === 102) return lit("false", 2, 0n);
    if (c === 110) return lit("null", 3, 0n);
    return fail(i);
  };

  let root: JV;
  try {
    ws();
    root = parseValue();
    ws();
    if (i < n) fail(i);
  } catch (e) {
    if (e instanceof PErr) return [-1n, BigInt(e.p)];
    throw e;
  }

  // Path parsing
  type Step = { t: "name" | "star" | "desc" | "idx"; name: string; idx: number };
  const p = path.map((x) => Number(x));
  const m = p.length;
  const steps: Step[] = [];
  const isNameCh = (c: number): boolean =>
    (c >= 65 && c <= 90) || (c >= 97 && c <= 122) || isDigit(c) || c === 95;
  try {
    if (m === 0 || p[0] !== 36) fail(0);
    let j = 1;
    const readName = (): string => {
      if (j >= m) fail(m);
      if (!isNameCh(p[j])) fail(j);
      let s = "";
      while (j < m && isNameCh(p[j])) { s += String.fromCharCode(p[j]); j++; }
      return s;
    };
    while (j < m) {
      const c = p[j];
      if (c === 46) {
        j++;
        if (j >= m) fail(m);
        const c2 = p[j];
        if (c2 === 42) { j++; steps.push({ t: "star", name: "", idx: 0 }); }
        else if (c2 === 46) { j++; steps.push({ t: "desc", name: readName(), idx: 0 }); }
        else if (isNameCh(c2)) steps.push({ t: "name", name: readName(), idx: 0 });
        else fail(j);
      } else if (c === 91) {
        j++;
        if (j >= m) fail(m);
        if (p[j] === 42) {
          j++;
          if (j >= m) fail(m);
          if (p[j] !== 93) fail(j);
          j++;
          steps.push({ t: "star", name: "", idx: 0 });
        } else {
          let neg = false;
          if (p[j] === 45) { neg = true; j++; }
          let cnt = 0;
          let val = 0;
          while (j < m && isDigit(p[j]) && cnt < 9) { val = val * 10 + (p[j] - 48); j++; cnt++; }
          if (j >= m) fail(m);
          if (cnt === 0) fail(j);
          if (p[j] !== 93) fail(j);
          j++;
          steps.push({ t: "idx", name: "", idx: neg ? -val : val });
        }
      } else {
        fail(j);
      }
    }
  } catch (e) {
    if (e instanceof PErr) return [-2n, BigInt(e.p)];
    throw e;
  }

  // Evaluate
  const desc = (v: JV, name: string, out: JV[]): void => {
    for (let k = 0; k < v.items.length; k++) {
      if (v.k === 5 && v.keys[k] === name) out.push(v.items[k]);
      desc(v.items[k], name, out);
    }
  };
  let list: JV[] = [root];
  for (const st of steps) {
    const next: JV[] = [];
    for (const v of list) {
      if (st.t === "name") {
        if (v.k === 5) {
          const k = v.keys.indexOf(st.name);
          if (k >= 0) next.push(v.items[k]);
        }
      } else if (st.t === "star") {
        if (v.k === 4 || v.k === 5) for (const x of v.items) next.push(x);
      } else if (st.t === "desc") {
        desc(v, st.name, next);
      } else {
        if (v.k === 4) {
          const L = v.items.length;
          const k = st.idx < 0 ? L + st.idx : st.idx;
          if (k >= 0 && k < L) next.push(v.items[k]);
        }
      }
    }
    list = next;
  }
  const out: bigint[] = [BigInt(list.length)];
  for (const v of list) {
    out.push(BigInt(v.k));
    if (v.k === 0 || v.k === 2 || v.k === 3) out.push(v.num);
    else if (v.k === 1) out.push(BigInt(v.slen));
    else out.push(BigInt(v.items.length));
  }
  return out;
}
