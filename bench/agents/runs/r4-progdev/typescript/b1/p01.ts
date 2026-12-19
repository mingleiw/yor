const INT_MIN = -(1n << 63n);
const INT_MAX = (1n << 63n) - 1n;
const IMM_LIM = 10n ** 12n;

function trimSp(s: string): string {
  let a = 0;
  let b = s.length;
  while (a < b && s[a] === " ") a++;
  while (b > a && s[b - 1] === " ") b--;
  return s.slice(a, b);
}

const NAME_RE = /^[a-z_][a-z0-9_]*$/;
const REG_RE = /^r[0-7]$/;
const IMM_RE = /^-?[0-9]+$/;

type Operand =
  | { k: "r"; v: number }
  | { k: "i"; v: bigint }
  | { k: "l"; v: string };

function classify(p: string): Operand | null {
  if (REG_RE.test(p)) return { k: "r", v: p.charCodeAt(1) - 48 };
  if (NAME_RE.test(p)) return { k: "l", v: p };
  if (IMM_RE.test(p)) {
    const v = BigInt(p);
    if (v >= -IMM_LIM && v <= IMM_LIM) return { k: "i", v };
    return null;
  }
  return null;
}

function isValidLabel(s: string): boolean {
  return NAME_RE.test(s) && !REG_RE.test(s);
}

const SIG: Map<string, string> = new Map([
  ["mov", "RV"], ["add", "RV"], ["sub", "RV"], ["mul", "RV"], ["div", "RV"], ["mod", "RV"],
  ["cmp", "VV"],
  ["jmp", "L"], ["jeq", "L"], ["jne", "L"], ["jlt", "L"], ["jgt", "L"], ["call", "L"],
  ["ret", ""], ["halt", ""],
  ["push", "V"], ["pop", "R"], ["out", "V"],
]);

interface ParsedLine {
  label: string | null;
  mn: string | null;
  pieces: string[];
}

interface Instr {
  mn: string;
  ops: Operand[];
}

function parseLine(line: string): ParsedLine {
  const sc = line.indexOf(";");
  if (sc >= 0) line = line.slice(0, sc);
  let label: string | null = null;
  let instr = line;
  const colon = line.indexOf(":");
  if (colon >= 0) {
    label = trimSp(line.slice(0, colon));
    instr = line.slice(colon + 1);
  }
  instr = trimSp(instr);
  if (instr === "") return { label, mn: null, pieces: [] };
  const sp = instr.indexOf(" ");
  const mn = sp >= 0 ? instr.slice(0, sp) : instr;
  const opText = sp >= 0 ? trimSp(instr.slice(sp + 1)) : "";
  const pieces = opText === "" ? [] : opText.split(",").map(trimSp);
  return { label, mn, pieces };
}

export function asm_vm(src: bigint[]): bigint[] {
  let text = "";
  for (const c of src) text += String.fromCharCode(Number(c));
  const lines = text.split("\n").map(parseLine);

  // Pass 1: label addresses and the defined set.
  const labelAddr = new Map<string, number>();
  let count = 0;
  for (const pl of lines) {
    if (pl.label !== null && isValidLabel(pl.label) && !labelAddr.has(pl.label)) {
      labelAddr.set(pl.label, count);
    }
    if (pl.mn !== null) count++;
  }

  // Pass 2: error checks, in line order.
  const prog: Instr[] = [];
  const seen = new Set<string>();
  for (let li = 0; li < lines.length; li++) {
    const pl = lines[li];
    const err = (e: number): bigint[] => [-1n, BigInt(li + 1), BigInt(e)];
    if (pl.label !== null) {
      if (!isValidLabel(pl.label)) return err(1);
      if (seen.has(pl.label)) return err(4);
      seen.add(pl.label);
    }
    if (pl.mn === null) continue;
    const sig = SIG.get(pl.mn);
    if (sig === undefined) return err(2);
    const ops: Operand[] = [];
    for (const p of pl.pieces) {
      const o = classify(p);
      if (o === null) return err(1);
      ops.push(o);
    }
    if (ops.length !== sig.length) return err(3);
    for (let i = 0; i < ops.length; i++) {
      const want = sig[i];
      const k = ops[i].k;
      const ok = want === "R" ? k === "r" : want === "V" ? k === "r" || k === "i" : k === "l";
      if (!ok) return err(3);
    }
    for (const o of ops) {
      if (o.k === "l" && !labelAddr.has(o.v)) return err(5);
    }
    prog.push({ mn: pl.mn, ops });
  }

  // Run.
  const regs: bigint[] = [0n, 0n, 0n, 0n, 0n, 0n, 0n, 0n];
  let flag = 0n;
  const ds: bigint[] = [];
  const cs: number[] = [];
  const out: bigint[] = [];
  let pc = 0;
  let n = 0;
  let status = 0;
  const val = (o: Operand): bigint => (o.k === "r" ? regs[o.v] : o.k === "i" ? o.v : 0n);
  const target = (o: Operand): number => labelAddr.get((o as { v: string }).v) as number;
  const inRange = (v: bigint): boolean => v >= INT_MIN && v <= INT_MAX;

  for (;;) {
    if (pc === prog.length) { status = 0; break; }
    if (n === 10000) { status = 1; break; }
    const ins = prog[pc];
    const ops = ins.ops;
    let fail = 0;
    let next = pc + 1;
    let halt = false;
    switch (ins.mn) {
      case "mov": regs[(ops[0] as { v: number }).v] = val(ops[1]); break;
      case "add": case "sub": case "mul": case "div": case "mod": {
        const r = (ops[0] as { v: number }).v;
        const a = regs[r];
        const b = val(ops[1]);
        let res: bigint;
        if (ins.mn === "add") res = a + b;
        else if (ins.mn === "sub") res = a - b;
        else if (ins.mn === "mul") res = a * b;
        else {
          if (b === 0n) { fail = 2; break; }
          res = ins.mn === "div" ? a / b : a % b;
        }
        if (ins.mn !== "mod" && !inRange(res)) { fail = 3; break; }
        regs[r] = res;
        break;
      }
      case "cmp": {
        const a = val(ops[0]);
        const b = val(ops[1]);
        flag = a < b ? -1n : a > b ? 1n : 0n;
        break;
      }
      case "jmp": next = target(ops[0]); break;
      case "jeq": if (flag === 0n) next = target(ops[0]); break;
      case "jne": if (flag !== 0n) next = target(ops[0]); break;
      case "jlt": if (flag < 0n) next = target(ops[0]); break;
      case "jgt": if (flag > 0n) next = target(ops[0]); break;
      case "call":
        if (cs.length >= 16) { fail = 5; break; }
        cs.push(pc + 1);
        next = target(ops[0]);
        break;
      case "ret":
        if (cs.length === 0) { fail = 5; break; }
        next = cs.pop() as number;
        break;
      case "push":
        if (ds.length >= 16) { fail = 4; break; }
        ds.push(val(ops[0]));
        break;
      case "pop":
        if (ds.length === 0) { fail = 4; break; }
        regs[(ops[0] as { v: number }).v] = ds.pop() as bigint;
        break;
      case "out":
        if (out.length >= 30) { fail = 6; break; }
        out.push(val(ops[0]));
        break;
      case "halt": halt = true; break;
    }
    if (fail !== 0) { status = fail; break; }
    n++;
    if (halt) { status = 0; break; }
    pc = next;
  }
  return [BigInt(status), BigInt(n), ...regs, ...out];
}
