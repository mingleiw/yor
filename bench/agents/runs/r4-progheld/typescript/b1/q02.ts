class Stop {
  constructor(public r: bigint[]) {}
}

export function make_build(src: bigint[], times: bigint[], goals: bigint[]): bigint[] {
  let s = "";
  for (const c of src) s += String.fromCharCode(Number(c));
  const lines = s.split("\n");
  const vars: (number[] | undefined)[] = new Array(26).fill(undefined);
  const normal: number[][] = [];
  const oo: number[][] = [];
  const hasRule: boolean[] = new Array(26).fill(false);
  const phony: boolean[] = new Array(26).fill(false);
  for (let i = 0; i < 26; i++) {
    normal.push([]);
    oo.push([]);
  }
  const strip = (x: string): string => x.replace(/^ +/, "").replace(/ +$/, "");
  const words = (x: string): string[] => x.split(" ").filter((w) => w.length > 0);
  const expandWord = (w: string): number[] | null => {
    if (/^[a-z]$/.test(w)) return [w.charCodeAt(0) - 97];
    if (/^\$[A-Z]$/.test(w)) {
      const v = vars[w.charCodeAt(1) - 65];
      if (v === undefined) return null;
      return v.slice();
    }
    return null;
  };

  for (let li = 0; li < lines.length; li++) {
    let line = lines[li];
    const h = line.indexOf("#");
    if (h >= 0) line = line.slice(0, h);
    if (/^ *$/.test(line)) continue;
    const bad = [-1n, BigInt(li + 1)];
    const eq = line.indexOf("=");
    const co = line.indexOf(":");
    if (eq >= 0 && (co < 0 || co > eq)) {
      const lhs = strip(line.slice(0, eq));
      if (!/^[A-Z]$/.test(lhs)) return bad;
      const val: number[] = [];
      for (const w of words(line.slice(eq + 1))) {
        const e = expandWord(w);
        if (e === null) return bad;
        val.push(...e);
      }
      vars[lhs.charCodeAt(0) - 65] = val;
    } else if (co >= 0) {
      const lhs = strip(line.slice(0, co));
      const ws = words(line.slice(co + 1));
      if (lhs === ".PHONY") {
        const ls: number[] = [];
        for (const w of ws) {
          const e = expandWord(w);
          if (e === null) return bad;
          ls.push(...e);
        }
        for (const x of ls) phony[x] = true;
      } else if (/^[a-z]$/.test(lhs)) {
        const tgt = lhs.charCodeAt(0) - 97;
        const nd: number[] = [];
        const od: number[] = [];
        let bars = 0;
        for (const w of ws) {
          if (w === "|") {
            bars++;
            if (bars > 1) return bad;
            continue;
          }
          const e = expandWord(w);
          if (e === null) return bad;
          if (bars === 0) nd.push(...e);
          else od.push(...e);
        }
        hasRule[tgt] = true;
        normal[tgt].push(...nd);
        oo[tgt].push(...od);
      } else {
        return bad;
      }
    } else {
      return bad;
    }
  }

  const t = times.slice();
  let mx = t[0];
  for (const x of t) if (x > mx) mx = x;
  let clock = 1n + mx;
  const state: number[] = new Array(26).fill(0);
  const rebuilt: bigint[] = [];

  const make = (x: number, y: number): void => {
    if (state[x] === 2) return;
    if (state[x] === 1) throw new Stop([-3n, BigInt(x)]);
    if (!hasRule[x] && !phony[x]) {
      if (t[x] >= 0n) {
        state[x] = 2;
        return;
      }
      throw new Stop([-2n, BigInt(x), BigInt(y)]);
    }
    state[x] = 1;
    for (const d of normal[x]) make(d, x);
    for (const d of oo[x]) make(d, x);
    let rb = phony[x] || t[x] === -1n;
    if (!rb) for (const d of normal[x]) if (t[d] > t[x]) rb = true;
    if (rb) {
      rebuilt.push(BigInt(x));
      t[x] = clock;
      clock += 1n;
    }
    state[x] = 2;
  };

  try {
    for (const g of goals) make(Number(g), -1);
  } catch (e) {
    if (e instanceof Stop) return e.r;
    throw e;
  }
  return [BigInt(rebuilt.length), ...rebuilt, ...goals.map((g) => t[Number(g)])];
}
