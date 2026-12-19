class Stop { constructor(public r: bigint[]) {} }

function trimSpaces(s: string): string {
  return s.replace(/^ +/, "").replace(/ +$/, "");
}

export function make_build(src: bigint[], times: bigint[], goals: bigint[]): bigint[] {
  let text = "";
  for (const x of src) text += String.fromCharCode(Number(x));
  const lines = text.split("\n");
  const vars = new Map<string, number[]>();
  const hasRule: boolean[] = new Array(26).fill(false);
  const phony: boolean[] = new Array(26).fill(false);
  const normal: number[][] = [];
  const order: number[][] = [];
  for (let i = 0; i < 26; i++) { normal.push([]); order.push([]); }

  const expand = (s: string, allowBar: boolean): { before: number[]; after: number[]; bars: number } | null => {
    const words = s.split(" ").filter((w) => w.length > 0);
    const before: number[] = [];
    const after: number[] = [];
    let bars = 0;
    for (const w of words) {
      const dst = bars === 0 ? before : after;
      if (/^[a-z]$/.test(w)) dst.push(w.charCodeAt(0) - 97);
      else if (/^\$[A-Z]$/.test(w) && vars.has(w[1])) dst.push(...(vars.get(w[1]) as number[]));
      else if (w === "|" && allowBar) bars++;
      else return null;
    }
    return { before, after, bars };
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
      const name = trimSpaces(line.slice(0, eq));
      if (!/^[A-Z]$/.test(name)) return bad;
      const r = expand(line.slice(eq + 1), false);
      if (r === null) return bad;
      vars.set(name, r.before.slice());
    } else if (co >= 0) {
      const t = trimSpaces(line.slice(0, co));
      const r = expand(line.slice(co + 1), true);
      if (r === null) return bad;
      if (t === ".PHONY") {
        if (r.bars > 0) return bad;
        for (const x of r.before) phony[x] = true;
      } else if (/^[a-z]$/.test(t)) {
        if (r.bars > 1) return bad;
        const x = t.charCodeAt(0) - 97;
        hasRule[x] = true;
        normal[x].push(...r.before);
        order[x].push(...r.after);
      } else return bad;
    } else return bad;
  }

  const tm = times.map((x) => Number(x));
  let clock = 1 + Math.max(...tm);
  const made: boolean[] = new Array(26).fill(false);
  const inprog: boolean[] = new Array(26).fill(false);
  const rebuilt: number[] = [];
  const make = (x: number, y: number): void => {
    if (made[x]) return;
    if (inprog[x]) throw new Stop([-3n, BigInt(x)]);
    if (!hasRule[x] && !phony[x]) {
      if (tm[x] >= 0) { made[x] = true; return; }
      throw new Stop([-2n, BigInt(x), BigInt(y)]);
    }
    inprog[x] = true;
    for (const d of normal[x]) make(d, x);
    for (const d of order[x]) make(d, x);
    inprog[x] = false;
    const rb = phony[x] || tm[x] === -1 || normal[x].some((d) => tm[d] > tm[x]);
    if (rb) { rebuilt.push(x); tm[x] = clock; clock++; }
    made[x] = true;
  };
  try {
    for (const g of goals) make(Number(g), -1);
  } catch (e) {
    if (e instanceof Stop) return e.r;
    throw e;
  }
  return [BigInt(rebuilt.length), ...rebuilt.map((x) => BigInt(x)), ...goals.map((g) => BigInt(tm[Number(g)]))];
}
